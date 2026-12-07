#!/usr/bin/env python3
"""MVE-2 collection-record importer and validator.

The collection record is defined in `collection_import.md`. This module converts
one record into the MVE-1 replay record and keeps the original physical label,
independence grade and invalid reason. Candidate fields come only from
`views.side_depth`, `views.top` and `candidate_features`; `views.independent` and
`ground_truth` are carried for evaluation only and are never read by the B/S/T
classifiers.

The timing contract:

* the release timestamp and the candidate frame timestamps must be tz-aware and
  comparable (the same declared clock domain when one is declared);
* the candidate frames must be at or after the release;
* the last candidate frame must be within 2.0 s of the release;
* `frame_span_ms` (last-first) and `release_to_first_ms`/`release_to_last_ms`
  are stored separately.

Invalid timing does not drop the record. It is preserved as an explicit
`unknown` reason; B can still run on its measurement, while the temporal group
is `unknown` because it cannot establish the window.

Usage:
    python3 tools/mve2_import.py \
        --input data/mve2_constructed.jsonl \
        --out-episodes data/mve2_run/episodes.jsonl \
        --out-report data/mve2_run/import_report.json \
        --out-markdown data/mve2_run/import_report.md
    python3 tools/mve2_import.py --self-test
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_RELEASE_WINDOW_MS = 2000.0

PHYSICAL_TO_GT = {
    "seated": "success",
    "rim_blocked": "failure",
    "lateral_offset": "failure",
    "wrong_slot": "failure",
    "rebound": "failure",
    "not_seated": "failure",
    "unknown": "unknown",
}

TIMING_REASONS = {
    "release_time_missing",
    "release_time_invalid",
    "release_time_not_comparable",
    "frame_timestamp_missing",
    "frame_timestamp_invalid",
    "frame_timestamp_not_comparable",
    "top_frame_timestamp_missing",
    "top_frame_timestamp_invalid",
    "top_frame_timestamp_not_comparable",
    "clock_domain_mismatch",
    "frame_span_negative",
    "frame_before_release",
    "top_frame_before_release",
    "window_exceeds_2s",
    "top_window_exceeds_2s",
}

ASSOCIATIONS = {
    "inside_target",
    "outside_target",
    "ambiguous",
    "target_not_visible",
    "object_not_visible",
}


def _finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _parse_timestamp(value: Any) -> tuple[datetime | None, str]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "missing"
    if not isinstance(value, str):
        return None, "invalid"
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None, "invalid"
    if parsed.tzinfo is None:
        return None, "not_comparable"
    return parsed.astimezone(timezone.utc), "ok"


def _frame_time(frame: Any) -> Any:
    if isinstance(frame, dict):
        for key in ("t", "timestamp", "capture_time", "time"):
            if key in frame:
                return frame[key]
        return None
    if isinstance(frame, str):
        return frame
    return None


def _frame_path(frame: Any) -> str | None:
    if isinstance(frame, dict):
        for key in ("path", "uri", "file"):
            value = frame.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None
    if isinstance(frame, str) and not _looks_like_timestamp(frame):
        return frame
    return None


def _looks_like_timestamp(value: str) -> bool:
    parsed, status = _parse_timestamp(value)
    return parsed is not None and status == "ok"


def _frames(view: dict[str, Any]) -> list[dict[str, Any]]:
    frames = view.get("frames")
    if not isinstance(frames, list):
        return []
    result = []
    for index, frame in enumerate(frames):
        raw = _frame_time(frame)
        parsed, status = (
            _parse_timestamp(raw) if raw is not None else (None, "missing")
        )
        result.append(
            {
                "index": index,
                "dt": parsed,
                "status": status,
                "path": _frame_path(frame),
                "raw_time": raw,
            }
        )
    return result


def _view(record: dict[str, Any], name: str) -> dict[str, Any]:
    views = record.get("views")
    if not isinstance(views, dict):
        return {}
    view = views.get(name)
    return view if isinstance(view, dict) else {}


def _domain(record: dict[str, Any], view: dict[str, Any]) -> str:
    value = view.get("clock_domain") or record.get("clock_domain") or ""
    return str(value).strip()


def _first_reason(current: str | None, reason: str) -> str:
    return current if current is not None else reason


def import_record(record: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Convert one collection record into a replay record and an audit row."""

    warnings: list[str] = []
    gt = record.get("ground_truth")
    gt = gt if isinstance(gt, dict) else {}
    candidate = record.get("candidate_features")
    candidate = candidate if isinstance(candidate, dict) else {}
    side = _view(record, "side_depth")
    top = _view(record, "top")
    independent = _view(record, "independent")

    episode_id = record.get("episode_id") or record.get("id")
    session_id = record.get("session_id")
    attempt_id = record.get("attempt_id")
    source = str(record.get("source") or "unknown")

    physical_label = str(
        gt.get("label") or record.get("physical_label") or ""
    ).strip().lower()
    if physical_label in PHYSICAL_TO_GT:
        gt_label = PHYSICAL_TO_GT[physical_label]
    elif physical_label in ("success", "failure", "unknown"):
        gt_label = physical_label
    else:
        gt_label = None
    independence = str(gt.get("independence") or "none").strip().lower()
    assessable = bool(
        episode_id and session_id and gt_label in ("success", "failure", "unknown")
    )

    reason: str | None = None
    if not episode_id:
        reason = "episode_id_missing"
    elif not session_id:
        reason = "session_id_missing"
    elif gt_label is None:
        reason = "ground_truth_missing"

    release_raw = record.get("t_release")
    release_dt, release_status = _parse_timestamp(release_raw)
    side_frames = _frames(side)
    top_frames = _frames(top)
    domains = {d for d in (_domain(record, side), _domain(record, top)) if d}
    if len(domains) > 1:
        clock_domain = "mixed"
    elif domains:
        clock_domain = next(iter(domains))
    else:
        clock_domain = "unspecified"

    timing: dict[str, Any] = {
        "release_time": release_raw,
        "release_parsed": release_dt.isoformat() if release_dt else None,
        "release_status": release_status,
        "clock_domain": clock_domain,
        "comparable": False,
        "frame_count": len(side_frames),
        "frame_span_ms": None,
        "release_to_first_ms": None,
        "release_to_last_ms": None,
        "within_2s": None,
        "valid": False,
        "reason": None,
    }

    timing_reason: str | None = None
    if len(domains) > 1:
        timing_reason = "clock_domain_mismatch"
    elif not side_frames:
        timing_reason = "frame_timestamp_missing"
    elif any(entry["status"] != "ok" for entry in side_frames):
        statuses = {entry["status"] for entry in side_frames}
        if "missing" in statuses:
            timing_reason = "frame_timestamp_missing"
        elif "not_comparable" in statuses:
            timing_reason = "frame_timestamp_not_comparable"
        else:
            timing_reason = "frame_timestamp_invalid"
    else:
        ordered_side = sorted(side_frames, key=lambda entry: entry["dt"])
        first_side = ordered_side[0]["dt"]
        last_side = ordered_side[-1]["dt"]
        timing["comparable"] = release_dt is not None
        timing["frame_span_ms"] = round(
            (last_side - first_side).total_seconds() * 1000.0, 3
        )
        if release_status != "ok":
            # The frame span is still measurable; the release-to-frame
            # distances are not. Keep the frame span and report the release
            # reason explicitly.
            timing_reason = f"release_time_{release_status}"
        else:
            timing["comparable"] = True
            timing["release_to_first_ms"] = round(
                (first_side - release_dt).total_seconds() * 1000.0, 3
            )
            timing["release_to_last_ms"] = round(
                (last_side - release_dt).total_seconds() * 1000.0, 3
            )
            timing["within_2s"] = (
                timing["release_to_first_ms"] >= 0.0
                and timing["release_to_last_ms"] <= MAX_RELEASE_WINDOW_MS
            )
            if timing["frame_span_ms"] < 0:
                timing_reason = "frame_span_negative"
            elif timing["release_to_first_ms"] < 0:
                timing_reason = "frame_before_release"
            elif timing["release_to_last_ms"] > MAX_RELEASE_WINDOW_MS:
                timing_reason = "window_exceeds_2s"
            if timing_reason is None and top_frames:
                if any(entry["status"] != "ok" for entry in top_frames):
                    statuses = {entry["status"] for entry in top_frames}
                    if "missing" in statuses:
                        timing_reason = "top_frame_timestamp_missing"
                    elif "not_comparable" in statuses:
                        timing_reason = "top_frame_timestamp_not_comparable"
                    else:
                        timing_reason = "top_frame_timestamp_invalid"
                else:
                    ordered_top = sorted(top_frames, key=lambda entry: entry["dt"])
                    top_first = ordered_top[0]["dt"]
                    top_last = ordered_top[-1]["dt"]
                    top_first_ms = (top_first - release_dt).total_seconds() * 1000.0
                    top_last_ms = (top_last - release_dt).total_seconds() * 1000.0
                    if top_first_ms < 0:
                        timing_reason = "top_frame_before_release"
                    elif top_last_ms > MAX_RELEASE_WINDOW_MS:
                        timing_reason = "top_window_exceeds_2s"

    timing["valid"] = timing_reason is None
    timing["reason"] = timing_reason
    reason = _first_reason(reason, timing_reason) if timing_reason else reason

    bottom = _finite(candidate.get("bottom_mm"))
    dy = _finite(candidate.get("dy_mm"))
    width = _finite(candidate.get("width_mm"))
    expected = _finite(candidate.get("expected_depth_m"))
    tolerance = _finite(candidate.get("tolerance_m"))
    if expected is None:
        expected = 0.00446
        warnings.append("expected_depth_defaulted")
    if tolerance is None:
        tolerance = 0.002
        warnings.append("tolerance_defaulted")
    for name, value in (
        ("bottom_mm", bottom),
        ("dy_mm", dy),
        ("width_mm", width),
    ):
        if value is None:
            candidate_reason = f"candidate_feature_missing:{name}"
            if reason is None:
                reason = candidate_reason
            else:
                warnings.append(candidate_reason)

    values: list[float] = []
    raw_values = candidate.get("bottom_values_mm")
    if raw_values is not None:
        if not isinstance(raw_values, list):
            candidate_reason = "candidate_feature_invalid:bottom_values_mm"
            if reason is None:
                reason = candidate_reason
            else:
                warnings.append(candidate_reason)
        else:
            for value in raw_values:
                number = _finite(value)
                if number is None:
                    candidate_reason = (
                        "candidate_feature_non_finite:bottom_values_mm"
                    )
                    if reason is None:
                        reason = candidate_reason
                    else:
                        warnings.append(candidate_reason)
                else:
                    values.append(number)

    raw_sigma = candidate.get("bottom_sigma_mm")
    sigma = _finite(raw_sigma)
    if raw_sigma is not None and sigma is None:
        candidate_reason = "candidate_feature_non_finite:bottom_sigma_mm"
        if reason is None:
            reason = candidate_reason
        else:
            warnings.append(candidate_reason)

    association = str(
        candidate.get("object_target_association")
        or top.get("association")
        or "ambiguous"
    ).strip().lower()
    if association not in ASSOCIATIONS:
        warnings.append(f"association_unknown:{association}")
        association = "ambiguous"

    timestamp_class = str(candidate.get("timestamp_class") or "captured").strip().lower()
    if timestamp_class not in ("captured", "derived", "absent"):
        warnings.append(f"timestamp_class_unknown:{timestamp_class}")
        timestamp_class = "absent"

    b_measurement = None
    if bottom is not None and dy is not None and width is not None:
        measured = _finite(candidate.get("measured_depth_m"))
        if measured is None:
            measured = bottom / 1000.0
        ordered_side = sorted(
            (entry for entry in side_frames if entry["dt"] is not None),
            key=lambda entry: entry["dt"],
        )
        first_side = ordered_side[0] if ordered_side else None
        span = timing["frame_span_ms"]
        if span is None:
            span = candidate.get("window_span_ms", 0)
        b_measurement = {
            "kind": "depth",
            "measured_depth_m": measured,
            "expected_depth_m": expected,
            "tolerance_m": tolerance,
            "bottom_mm": bottom,
            "dy_mm": dy,
            "dx_mm": _finite(candidate.get("dx_mm")) or 0.0,
            "width_mm": width,
            "frames": len(side_frames),
            "window_span_ms": span,
            "bottom_values_mm": values,
            "bottom_sigma_mm": sigma,
            "object_present": bool(candidate.get("object_present", False)),
            "target_visible": bool(candidate.get("target_visible", False)),
            "scene_shift": bool(candidate.get("scene_shift", False)),
            "mask_fragmented": bool(candidate.get("mask_fragmented", False)),
            "after_release": True,
            "timestamp": first_side["dt"].isoformat() if first_side else None,
            "timestamp_class": timestamp_class,
            "timestamp_source": "side_depth captured frames",
            "source": str(side.get("source") or "side_depth"),
        }

    ordered_top = sorted(
        (entry for entry in top_frames if entry["dt"] is not None),
        key=lambda entry: entry["dt"],
    )
    last_top = ordered_top[-1] if ordered_top else None
    after_release = {
        "present": bool(top_frames),
        "kind": "top_crop",
        "path": last_top["path"] if last_top else None,
        "source_valid": bool(top.get("calibration_id"))
        and bool(top_frames)
        and association not in ("unknown",),
        "target_visible": bool(candidate.get("target_visible", False)),
        "object_visible": bool(candidate.get("object_present", False)),
        "association": association,
        "after_release": True,
        "timestamp": last_top["dt"].isoformat() if last_top else None,
        "timestamp_class": timestamp_class,
        "timestamp_source": "top captured frame",
        "note": "candidate-visible top view; the independent view was not consumed",
    }

    ground_truth = {
        "label": gt_label,
        "physical_label": physical_label or None,
        "source": gt.get("source", "unknown"),
        "confidence": gt.get("confidence", "unknown"),
        "independence": independence,
        "note": gt.get("note", ""),
    }

    validation_status = (
        "valid"
        if reason is None
        and timing["valid"]
        and b_measurement is not None
        and assessable
        else "invalid"
    )
    if reason is None and not assessable:
        reason = "ground_truth_missing"

    replay_record = {
        "episode_id": episode_id,
        "group": session_id or "mve2",
        "attempt_id": attempt_id,
        "session_id": session_id,
        "stage": "place",
        "assessable": assessable,
        "command_outcome": str(record.get("command_outcome") or "UNKNOWN").upper(),
        "command_source": "mve2_collection",
        "ground_truth": ground_truth,
        "b_measurement": b_measurement,
        "after_release": after_release,
        "observations": [
            entry["path"]
            for entry in side_frames + top_frames
            if entry["path"] is not None
        ],
        "latency_ms": timing["release_to_last_ms"] if timing["valid"] else None,
        "latency_source": (
            "captured frame timestamps"
            if timing["valid"]
            else f"timing_invalid:{timing['reason']}"
        ),
        "notes": str(record.get("note") or ""),
        "mve2": {
            "source": source,
            "validation": {
                "status": validation_status,
                "reason": reason,
                "warnings": warnings,
            },
            "timing": timing,
            "physical_label": physical_label or None,
            "candidate_visible_only": True,
            "candidate_views": ["side_depth", "top"],
            "independent_view_present": bool(independent),
            "clock_domain": clock_domain,
        },
    }

    audit_row = {
        "episode_id": episode_id,
        "session_id": session_id,
        "attempt_id": attempt_id,
        "source": source,
        "status": validation_status,
        "reason": reason,
        "warnings": warnings,
        "assessable": assessable,
        "physical_label": physical_label or None,
        "ground_truth_label": gt_label,
        "independence": independence,
        "candidate_visible_only": True,
        "independent_view_present": bool(independent),
        "timing": timing,
        "candidate_fields": sorted(candidate.keys()),
    }
    return replay_record, audit_row


def load_records(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        records = []
        for number, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{number}: {exc}") from exc
            if not isinstance(record, dict):
                raise SystemExit(f"{path}:{number}: record is not an object")
            records.append(record)
        return records
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path}: {exc}") from exc
    if isinstance(payload, dict):
        return [payload]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    raise SystemExit(f"{path}: expected an object, array or JSONL")


def import_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    replay_records = []
    audit_rows = []
    for record in records:
        replay_record, audit_row = import_record(record)
        replay_records.append(replay_record)
        audit_rows.append(audit_row)
    reasons: dict[str, int] = {}
    for row in audit_rows:
        if row["reason"]:
            reasons[row["reason"]] = reasons.get(row["reason"], 0) + 1
    summary = {
        "inputs": len(records),
        "valid": sum(1 for row in audit_rows if row["status"] == "valid"),
        "invalid": sum(1 for row in audit_rows if row["status"] == "invalid"),
        "assessable": sum(1 for row in audit_rows if row["assessable"]),
        "not_assessable": sum(1 for row in audit_rows if not row["assessable"]),
        "reasons": reasons,
    }
    return replay_records, audit_rows, summary


def render_import_markdown(rows: list[dict[str, Any]], summary: dict[str, Any]) -> str:
    lines = [
        "# MVE-2 import report",
        "",
        (
            f"Inputs: {summary['inputs']} · valid: {summary['valid']} · "
            f"invalid: {summary['invalid']} · assessable: "
            f"{summary['assessable']} · not assessable: "
            f"{summary['not_assessable']}"
        ),
        "",
        "| Episode | Source | Status | Reason | Assessable | Physical label | GT | Independence | Frame span ms | Release→first ms | Release→last ms | Within 2 s |",
        "|---|---|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for row in rows:
        timing = row["timing"]
        lines.append(
            f"| {row['episode_id']} | {row['source']} | {row['status']} | "
            f"{row['reason'] or ''} | {row['assessable']} | "
            f"{row['physical_label'] or ''} | {row['ground_truth_label'] or ''} | "
            f"{row['independence']} | {timing['frame_span_ms']} | "
            f"{timing['release_to_first_ms']} | {timing['release_to_last_ms']} | "
            f"{timing['within_2s']} |"
        )
    return "\n".join(lines) + "\n"


def _fixture() -> dict[str, Any]:
    return {
        "episode_id": "mve2-self-test",
        "session_id": "mve2-self-test",
        "attempt_id": "mve2-self-test-001",
        "source": "synthetic",
        "clock_domain": "utc",
        "t_release": "2026-12-07T12:00:00.000Z",
        "command_outcome": "COMPLETED",
        "views": {
            "side_depth": {
                "source": "side",
                "calibration_id": "side",
                "clock_domain": "utc",
                "frames": [
                    {"t": "2026-12-07T12:00:00.100Z", "path": "side_1.png"},
                    {"t": "2026-12-07T12:00:00.200Z", "path": "side_2.png"},
                    {"t": "2026-12-07T12:00:00.300Z", "path": "side_3.png"},
                    {"t": "2026-12-07T12:00:00.400Z", "path": "side_4.png"},
                ],
            },
            "top": {
                "source": "top",
                "calibration_id": "top",
                "clock_domain": "utc",
                "frames": [{"t": "2026-12-07T12:00:00.400Z", "path": "top_1.png"}],
            },
        },
        "candidate_features": {
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "width_mm": 128.0,
            "bottom_sigma_mm": 0.05,
            "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "object_target_association": "inside_target",
            "timestamp_class": "captured",
        },
        "ground_truth": {
            "label": "seated",
            "source": "synthetic",
            "independence": "constructed",
        },
    }


def _self_test() -> None:
    base = _fixture()
    replay_record, row = import_record(base)
    assert row["status"] == "valid", row
    assert row["reason"] is None
    assert row["timing"]["frame_span_ms"] == 300.0
    assert row["timing"]["release_to_first_ms"] == 100.0
    assert row["timing"]["release_to_last_ms"] == 400.0
    assert row["timing"]["within_2s"] is True
    assert replay_record["b_measurement"]["frames"] == 4
    assert replay_record["b_measurement"]["window_span_ms"] == 300.0

    missing_release = {**base}
    missing_release.pop("t_release")
    _, row = import_record(missing_release)
    assert row["status"] == "invalid"
    assert row["reason"] == "release_time_missing"
    assert row["timing"]["frame_span_ms"] == 300.0
    assert row["timing"]["release_to_first_ms"] is None
    assert row["assessable"] is True

    late = json.loads(json.dumps(base))
    late["views"]["side_depth"]["frames"][-1]["t"] = "2026-12-07T12:00:02.100Z"
    _, row = import_record(late)
    assert row["status"] == "invalid"
    assert row["reason"] == "window_exceeds_2s"

    mismatch = json.loads(json.dumps(base))
    mismatch["views"]["top"]["clock_domain"] = "monotonic"
    _, row = import_record(mismatch)
    assert row["status"] == "invalid"
    assert row["reason"] == "clock_domain_mismatch"

    naive = json.loads(json.dumps(base))
    naive["t_release"] = "2026-12-07T12:00:00"
    _, row = import_record(naive)
    assert row["status"] == "invalid"
    assert row["reason"] == "release_time_not_comparable"

    missing_dy = json.loads(json.dumps(base))
    missing_dy["candidate_features"].pop("dy_mm")
    _, row = import_record(missing_dy)
    assert row["status"] == "invalid"
    assert row["reason"] == "candidate_feature_missing:dy_mm"

    print("self-test OK")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--out-episodes", type=Path)
    parser.add_argument("--out-report", type=Path)
    parser.add_argument("--out-markdown", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        _self_test()
        return 0
    if not args.input:
        parser.error("--input is required unless --self-test is used")

    records = load_records(args.input)
    replay_records, audit_rows, summary = import_records(records)

    if args.out_episodes:
        args.out_episodes.parent.mkdir(parents=True, exist_ok=True)
        with args.out_episodes.open("w", encoding="utf-8") as handle:
            for record in replay_records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    if args.out_report:
        args.out_report.parent.mkdir(parents=True, exist_ok=True)
        args.out_report.write_text(
            json.dumps({"summary": summary, "rows": audit_rows}, indent=1) + "\n",
            encoding="utf-8",
        )
    if args.out_markdown:
        args.out_markdown.parent.mkdir(parents=True, exist_ok=True)
        args.out_markdown.write_text(
            render_import_markdown(audit_rows, summary), encoding="utf-8"
        )

    print(render_import_markdown(audit_rows, summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
