#!/usr/bin/env python3
"""MVE-2 collection-record importer and validator.

Converts the concrete collection record (`collection_import.md`) into the
MVE-1 replay record, preserving IDs, physical label, independence, trial class
and invalid reason. Candidate fields come only from `views.side_depth`,
`views.top` and `candidate_features`; `views.independent` and `ground_truth` are
evaluation-only.

Hardening added for the first real pre-collection:

* release/side/top capture **time source** is checked; a non-captured source
  (file mtime, derived) is an explicit reason and the temporal verdict cannot
  succeed;
* every view declares a clock domain and a frame clock domain; a cross-domain
  view needs an explicit, traceable `time_conversion` with `from_domain`,
  `to_domain`, finite `offset_ms`, `method` and `evidence`;
* side-depth calibration is required;
* a per-frame depth sequence is required; the sequence must cover every frame,
  have no non-finite value, and match the frame count;
* duplicate `episode_id` is detected before aggregation; every conflicting
  record is retained for audit, marked `duplicate_episode_id`, excluded from
  the denominators, and the entry exits with a distinct error code.

The timing contract stores `frame_span_ms` (last-first) separately from
`release_to_first_ms` / `release_to_last_ms`; the last frame must be within
2.0 s of release.

Usage:
    python3 tools/mve2_import.py \
        --input data/mve2_constructed.jsonl \
        --out-episodes data/mve2_precollection_constructed/episodes.jsonl \
        --out-report data/mve2_precollection_constructed/import_report.json \
        --out-markdown data/mve2_precollection_constructed/import_report.md
    python3 tools/mve2_import.py --self-test
"""

from __future__ import annotations

import argparse
import copy
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

MAX_RELEASE_WINDOW_MS = 2000.0
CAPTURED_TIME_SOURCES = {"sensor_capture", "captured"}
KNOWN_TIME_SOURCES = CAPTURED_TIME_SOURCES | {
    "derived",
    "file_mtime",
    "session_log",
    "unknown",
}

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
    "release_clock_domain_missing",
    "clock_domain_mismatch",
    "time_conversion_incomplete",
    "frame_timestamp_missing",
    "frame_timestamp_invalid",
    "frame_timestamp_not_comparable",
    "top_frame_timestamp_missing",
    "top_frame_timestamp_invalid",
    "top_frame_timestamp_not_comparable",
    "frame_span_negative",
    "frame_before_release",
    "top_frame_before_release",
    "window_exceeds_2s",
    "top_window_exceeds_2s",
}

DEPTH_SEQUENCE_REASONS = {
    "depth_sequence_missing",
    "depth_sequence_frame_mismatch",
    "depth_sequence_non_finite",
    "depth_sequence_invalid",
}

CALIBRATION_REASONS = {
    "side_depth_calibration_missing",
    "top_calibration_missing",
}

TIME_SOURCE_REASONS = {
    "release_time_source_missing",
    "release_time_source_not_captured",
    "side_time_source_missing",
    "side_time_source_not_captured",
    "top_time_source_missing",
    "top_time_source_not_captured",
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


def _frame_depth(frame: Any) -> Any:
    if isinstance(frame, dict):
        for key in ("depth_mm", "bottom_mm", "value_mm"):
            if key in frame:
                return frame[key]
        measurement = frame.get("measurement")
        if isinstance(measurement, dict):
            for key in ("depth_mm", "bottom_mm", "value_mm"):
                if key in measurement:
                    return measurement[key]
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
                "original_dt": parsed,
                "status": status,
                "path": _frame_path(frame),
                "raw_time": raw,
                "frame": frame,
            }
        )
    return result


def _view(record: dict[str, Any], name: str) -> dict[str, Any]:
    views = record.get("views")
    if not isinstance(views, dict):
        return {}
    view = views.get(name)
    return view if isinstance(view, dict) else {}


def _time_source(record: dict[str, Any], view: dict[str, Any], kind: str) -> str:
    if kind == "release":
        raw = record.get("release_time_source") or record.get("time_source")
    else:
        raw = view.get("time_source")
    value = str(raw or "unknown").strip().lower()
    return value if value in KNOWN_TIME_SOURCES else value


def _time_conversion(
    view: dict[str, Any], view_domain: str, release_domain: str
) -> tuple[dict[str, Any] | None, str]:
    raw = view.get("time_conversion")
    if not isinstance(raw, dict):
        return None, "missing"
    from_domain = str(raw.get("from_domain") or "").strip()
    to_domain = str(raw.get("to_domain") or "").strip()
    offset = _finite(raw.get("offset_ms"))
    method = str(raw.get("method") or "").strip()
    evidence = str(raw.get("evidence") or "").strip()
    if from_domain != view_domain or to_domain != release_domain:
        return None, "incomplete"
    if offset is None or not method or not evidence:
        return None, "incomplete"
    return (
        {
            "from_domain": from_domain,
            "to_domain": to_domain,
            "offset_ms": offset,
            "method": method,
            "evidence": evidence,
        },
        "ok",
    )


def _apply_conversion(
    frames: list[dict[str, Any]], conversion: dict[str, Any]
) -> None:
    offset = timedelta(milliseconds=conversion["offset_ms"])
    for entry in frames:
        if entry["dt"] is not None:
            entry["original_dt"] = entry["dt"]
            entry["dt"] = entry["dt"] + offset


def _first_reason(current: str | None, reason: str | None) -> str | None:
    if current is not None:
        return current
    return reason


def _trial_class(record: dict[str, Any], source: str) -> str:
    explicit = str(record.get("trial_class") or "").strip().lower()
    if explicit in {"real", "constructed", "fixture"}:
        return explicit
    if source == "constructed":
        return "constructed"
    if source in {"pre_collection", "real", "hardware"}:
        return "real"
    if source == "fixture":
        return "fixture"
    return "unknown"


def import_record(
    record: dict[str, Any], input_index: int = 0
) -> tuple[dict[str, Any], dict[str, Any]]:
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
    trial_class = _trial_class(record, source)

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
    release_domain = str(
        record.get("clock_domain") or record.get("release_clock_domain") or ""
    ).strip()
    release_source = _time_source(record, {}, "release")
    side_domain = str(side.get("clock_domain") or release_domain or "").strip()
    top_domain = str(top.get("clock_domain") or release_domain or "").strip()
    side_source = _time_source(record, side, "side")
    top_source = _time_source(record, top, "top")

    side_frames = _frames(side)
    top_frames = _frames(top)

    if not release_domain:
        reason = _first_reason(reason, "release_clock_domain_missing")
    if release_source not in CAPTURED_TIME_SOURCES:
        reason = _first_reason(
            reason,
            "release_time_source_missing"
            if release_source in ("unknown", "")
            else "release_time_source_not_captured",
        )
    if side_source not in CAPTURED_TIME_SOURCES:
        reason = _first_reason(
            reason,
            "side_time_source_missing"
            if side_source in ("unknown", "")
            else "side_time_source_not_captured",
        )
    if top_frames and top_source not in CAPTURED_TIME_SOURCES:
        reason = _first_reason(
            reason,
            "top_time_source_missing"
            if top_source in ("unknown", "")
            else "top_time_source_not_captured",
        )

    time_conversions: list[dict[str, Any]] = []
    if release_domain and side_domain and side_domain != release_domain:
        conversion, status = _time_conversion(
            side, side_domain, release_domain
        )
        if status == "missing":
            reason = _first_reason(reason, "clock_domain_mismatch")
        elif status == "incomplete":
            reason = _first_reason(reason, "time_conversion_incomplete")
        else:
            _apply_conversion(side_frames, conversion)
            assert conversion is not None
            conversion["view"] = "side_depth"
            time_conversions.append(conversion)
    if release_domain and top_domain and top_domain != release_domain:
        conversion, status = _time_conversion(top, top_domain, release_domain)
        if status == "missing":
            reason = _first_reason(reason, "clock_domain_mismatch")
        elif status == "incomplete":
            reason = _first_reason(reason, "time_conversion_incomplete")
        else:
            _apply_conversion(top_frames, conversion)
            assert conversion is not None
            conversion["view"] = "top"
            time_conversions.append(conversion)

    side_calibration = str(side.get("calibration_id") or "").strip()
    top_calibration = str(top.get("calibration_id") or "").strip()
    if not side_calibration:
        reason = _first_reason(reason, "side_depth_calibration_missing")
    if top_frames and not top_calibration:
        reason = _first_reason(reason, "top_calibration_missing")

    domains = {d for d in (release_domain, side_domain, top_domain) if d}
    clock_domain = (
        "mixed" if len(domains) > 1 and not time_conversions else
        (release_domain or ("mixed" if len(domains) > 1 else "unspecified"))
    )

    timing: dict[str, Any] = {
        "release_time": release_raw,
        "release_parsed": release_dt.isoformat() if release_dt else None,
        "release_status": release_status,
        "release_domain": release_domain or None,
        "release_time_source": release_source,
        "side_domain": side_domain or None,
        "side_time_source": side_source,
        "top_domain": top_domain or None,
        "top_time_source": top_source,
        "time_conversions": time_conversions,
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
    if not side_frames:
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
            # The captured frames still give a frame span; the release-to-frame
            # distances are not available.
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
    reason = _first_reason(reason, timing_reason)

    frame_depths = [_frame_depth(entry["frame"]) for entry in side_frames]
    depth_reason: str | None = None
    depth_source: str | None = None
    depth_values: list[float] = []
    depth_value_count = 0
    if any(value is not None for value in frame_depths):
        depth_value_count = len(frame_depths)
        if any(value is None for value in frame_depths):
            depth_reason = "depth_sequence_frame_mismatch"
        else:
            numbers = [_finite(value) for value in frame_depths]
            if any(number is None for number in numbers):
                depth_reason = "depth_sequence_non_finite"
            else:
                depth_values = [number for number in numbers if number is not None]
                depth_source = "side_depth.frames"
    elif candidate.get("bottom_values_mm") is not None:
        raw_values = candidate.get("bottom_values_mm")
        if not isinstance(raw_values, list):
            depth_reason = "depth_sequence_invalid"
        else:
            depth_value_count = len(raw_values)
            if len(raw_values) != len(side_frames):
                depth_reason = "depth_sequence_frame_mismatch"
            else:
                numbers = [_finite(value) for value in raw_values]
                if any(number is None for number in numbers):
                    depth_reason = "depth_sequence_non_finite"
                else:
                    depth_values = [
                        number for number in numbers if number is not None
                    ]
                    depth_source = "candidate_features.bottom_values_mm"
    else:
        depth_reason = "depth_sequence_missing"

    if depth_reason:
        reason = _first_reason(reason, depth_reason)
    depth_sequence = {
        "source": depth_source,
        "frame_count": len(side_frames),
        "value_count": depth_value_count,
        "values_mm": depth_values if depth_reason is None else [],
        "valid": depth_reason is None,
        "reason": depth_reason,
    }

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
            "bottom_values_mm": depth_values if depth_reason is None else [],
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
        "source_valid": bool(top_calibration)
        and bool(top_frames)
        and association != "unknown",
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

    time_sources = {
        "release": release_source,
        "side_depth": side_source,
        "top": top_source,
    }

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
            "trial_class": trial_class,
            "formal_eligible": False,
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
            "clock_domain": release_domain or None,
            "time_sources": time_sources,
            "time_conversions": time_conversions,
            "depth_sequence": depth_sequence,
            "side_calibration_id": side_calibration or None,
            "top_calibration_id": top_calibration or None,
            "release_domain": release_domain or None,
            "side_domain": side_domain or None,
            "top_domain": top_domain or None,
        },
    }

    audit_row = {
        "episode_id": episode_id,
        "session_id": session_id,
        "attempt_id": attempt_id,
        "source": source,
        "trial_class": trial_class,
        "status": validation_status,
        "reason": reason,
        "warnings": warnings,
        "assessable": assessable,
        "formal_eligible": False,
        "duplicate_of": None,
        "conflict_group": None,
        "physical_label": physical_label or None,
        "ground_truth_label": gt_label,
        "independence": independence,
        "candidate_visible_only": True,
        "independent_view_present": bool(independent),
        "timing": timing,
        "time_sources": time_sources,
        "time_conversions": time_conversions,
        "depth_sequence": depth_sequence,
        "side_calibration_id": side_calibration or None,
        "top_calibration_id": top_calibration or None,
        "candidate_fields": sorted(candidate.keys()),
        "input_index": input_index,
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


def import_records(
    records: list[dict[str, Any]]
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
    list[dict[str, Any]],
]:
    ids = [record.get("episode_id") or record.get("id") for record in records]
    counts = Counter(eid for eid in ids if eid)
    duplicate_ids = {eid for eid, count in counts.items() if count > 1}
    duplicate_indices: dict[str, list[int]] = defaultdict(list)
    for index, eid in enumerate(ids):
        if eid in duplicate_ids:
            duplicate_indices[eid].append(index)

    replay_records = []
    audit_rows = []
    for index, record in enumerate(records):
        replay_record, audit_row = import_record(record, index)
        eid = audit_row["episode_id"]
        if eid in duplicate_ids:
            original_reason = audit_row["reason"]
            audit_row["status"] = "duplicate"
            audit_row["reason"] = "duplicate_episode_id"
            audit_row["duplicate_of"] = eid
            audit_row["conflict_group"] = eid
            audit_row["assessable"] = False
            audit_row["formal_eligible"] = False
            if original_reason:
                audit_row["warnings"].append(
                    f"original_reason:{original_reason}"
                )
            replay_record["assessable"] = False
            replay_record["mve2"]["validation"]["status"] = "conflict"
            replay_record["mve2"]["validation"]["reason"] = (
                "duplicate_episode_id"
            )
            replay_record["mve2"]["formal_eligible"] = False
        else:
            formal_eligible = (
                audit_row["trial_class"] == "real"
                and audit_row["assessable"]
                and audit_row["status"] == "valid"
                and audit_row["independence"] == "independent"
            )
            audit_row["formal_eligible"] = formal_eligible
            replay_record["mve2"]["formal_eligible"] = formal_eligible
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
        "duplicates": sum(1 for row in audit_rows if row["status"] == "duplicate"),
        "assessable": sum(1 for row in audit_rows if row["assessable"]),
        "not_assessable": sum(
            1 for row in audit_rows if not row["assessable"]
        ),
        "formal_eligible": sum(
            1 for row in audit_rows if row["formal_eligible"]
        ),
        "constructed": sum(
            1
            for row in audit_rows
            if row["trial_class"] == "constructed" and row["assessable"]
        ),
        "fixture": sum(
            1
            for row in audit_rows
            if row["trial_class"] == "fixture" and row["assessable"]
        ),
        "reasons": reasons,
    }

    conflicts = []
    for eid, indices in duplicate_indices.items():
        conflicts.append(
            {
                "episode_id": eid,
                "input_indices": indices,
                "rows": [audit_rows[index] for index in indices],
            }
        )

    return replay_records, audit_rows, summary, conflicts


def render_import_markdown(
    rows: list[dict[str, Any]],
    summary: dict[str, Any],
    conflicts: list[dict[str, Any]] | None = None,
) -> str:
    lines = [
        "# MVE-2 import report",
        "",
        (
            f"Inputs: {summary['inputs']} · valid: {summary['valid']} · "
            f"invalid: {summary['invalid']} · duplicates: "
            f"{summary['duplicates']} · assessable: {summary['assessable']} · "
            f"not assessable: {summary['not_assessable']} · formal-eligible: "
            f"{summary['formal_eligible']} · constructed: "
            f"{summary['constructed']} · fixture: {summary['fixture']}"
        ),
        "",
        "| Episode | Source | Class | Status | Reason | Formal | GT | Independence | Frame span ms | Release→first ms | Release→last ms | Time source | Depth sequence |",
        "|---|---|---|---|---|---|---|---|---:|---:|---:|---|---|",
    ]
    for row in rows:
        timing = row["timing"]
        depth = row["depth_sequence"]
        lines.append(
            f"| {row['episode_id']} | {row['source']} | {row['trial_class']} | "
            f"{row['status']} | {row['reason'] or ''} | "
            f"{row['formal_eligible']} | {row['ground_truth_label'] or ''} | "
            f"{row['independence']} | {timing['frame_span_ms']} | "
            f"{timing['release_to_first_ms']} | {timing['release_to_last_ms']} | "
            f"{timing['release_time_source']} / {timing['side_time_source']} / "
            f"{timing['top_time_source']} | "
            f"{depth['source'] or ''} ({depth['value_count']}/{depth['frame_count']})"
            f"{'' if depth['valid'] else ' ' + str(depth['reason'])} |"
        )
    if conflicts:
        lines.append("")
        lines.append("## Duplicate episode_id conflicts")
        lines.append("")
        for conflict in conflicts:
            lines.append(
                f"- `{conflict['episode_id']}` at input indices "
                f"{conflict['input_indices']}: all records retained for audit "
                "and excluded from the denominators."
            )
    return "\n".join(lines) + "\n"


def _fixture() -> dict[str, Any]:
    return {
        "episode_id": "mve2-self-test",
        "session_id": "mve2-self-test",
        "attempt_id": "mve2-self-test-001",
        "source": "fixture",
        "trial_class": "fixture",
        "time_source": "sensor_capture",
        "clock_domain": "utc",
        "t_release": "2026-12-07T12:00:00.000Z",
        "command_outcome": "COMPLETED",
        "views": {
            "side_depth": {
                "source": "side",
                "calibration_id": "side",
                "clock_domain": "utc",
                "time_source": "sensor_capture",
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
                "time_source": "sensor_capture",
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
    assert row["depth_sequence"]["valid"] is True
    assert row["depth_sequence"]["value_count"] == 4
    assert replay_record["b_measurement"]["frames"] == 4
    assert replay_record["b_measurement"]["window_span_ms"] == 300.0

    missing_release = copy.deepcopy(base)
    missing_release.pop("t_release")
    _, row = import_record(missing_release)
    assert row["status"] == "invalid"
    assert row["reason"] == "release_time_missing"
    assert row["timing"]["frame_span_ms"] == 300.0
    assert row["timing"]["release_to_first_ms"] is None
    assert row["assessable"] is True

    late = copy.deepcopy(base)
    late["views"]["side_depth"]["frames"][-1]["t"] = "2026-12-07T12:00:02.100Z"
    _, row = import_record(late)
    assert row["status"] == "invalid"
    assert row["reason"] == "window_exceeds_2s"

    missing_calibration = copy.deepcopy(base)
    missing_calibration["views"]["side_depth"].pop("calibration_id")
    _, row = import_record(missing_calibration)
    assert row["status"] == "invalid"
    assert row["reason"] == "side_depth_calibration_missing"

    missing_depth = copy.deepcopy(base)
    missing_depth["candidate_features"].pop("bottom_values_mm")
    _, row = import_record(missing_depth)
    assert row["status"] == "invalid"
    assert row["reason"] == "depth_sequence_missing"

    mismatch = copy.deepcopy(base)
    mismatch["candidate_features"]["bottom_values_mm"] = [4.45, 4.46, 4.46]
    _, row = import_record(mismatch)
    assert row["status"] == "invalid"
    assert row["reason"] == "depth_sequence_frame_mismatch"

    nonfinite = copy.deepcopy(base)
    nonfinite["candidate_features"]["bottom_values_mm"] = [
        4.45,
        "NaN",
        4.46,
        4.45,
    ]
    _, row = import_record(nonfinite)
    assert row["status"] == "invalid"
    assert row["reason"] == "depth_sequence_non_finite"

    cross_domain = copy.deepcopy(base)
    cross_domain["views"]["side_depth"]["clock_domain"] = "side_clock"
    _, row = import_record(cross_domain)
    assert row["status"] == "invalid"
    assert row["reason"] == "clock_domain_mismatch"

    converted = copy.deepcopy(base)
    converted["views"]["side_depth"]["clock_domain"] = "side_clock"
    converted["views"]["side_depth"]["time_conversion"] = {
        "from_domain": "side_clock",
        "to_domain": "utc",
        "offset_ms": 1000.0,
        "method": "session_log_offset",
        "evidence": "self-test",
    }
    for frame in converted["views"]["side_depth"]["frames"]:
        frame["t"] = frame["t"].replace("12:00:00", "11:59:59")
    replay_record, row = import_record(converted)
    assert row["status"] == "valid", row
    assert row["timing"]["release_to_first_ms"] == 100.0
    assert row["timing"]["frame_span_ms"] == 300.0
    assert len(row["time_conversions"]) == 1
    assert row["time_conversions"][0]["view"] == "side_depth"

    derived_release = copy.deepcopy(base)
    derived_release["time_source"] = "file_mtime"
    _, row = import_record(derived_release)
    assert row["status"] == "invalid"
    assert row["reason"] == "release_time_source_not_captured"

    derived_side = copy.deepcopy(base)
    derived_side["views"]["side_depth"]["time_source"] = "file_mtime"
    _, row = import_record(derived_side)
    assert row["status"] == "invalid"
    assert row["reason"] == "side_time_source_not_captured"

    missing_dy = copy.deepcopy(base)
    missing_dy["candidate_features"].pop("dy_mm")
    _, row = import_record(missing_dy)
    assert row["status"] == "invalid"
    assert row["reason"] == "candidate_feature_missing:dy_mm"

    duplicate_a = copy.deepcopy(base)
    duplicate_a["episode_id"] = "duplicate-id"
    duplicate_b = copy.deepcopy(base)
    duplicate_b["episode_id"] = "duplicate-id"
    duplicate_b["attempt_id"] = "mve2-self-test-002"
    replay_records, rows, summary, conflicts = import_records(
        [duplicate_a, duplicate_b]
    )
    assert summary["duplicates"] == 2
    assert len(conflicts) == 1
    assert conflicts[0]["episode_id"] == "duplicate-id"
    assert all(row["status"] == "duplicate" for row in rows)
    assert all(not record["assessable"] for record in replay_records)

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
    replay_records, audit_rows, summary, conflicts = import_records(records)

    if args.out_episodes:
        args.out_episodes.parent.mkdir(parents=True, exist_ok=True)
        with args.out_episodes.open("w", encoding="utf-8") as handle:
            for record in replay_records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    if args.out_report:
        args.out_report.parent.mkdir(parents=True, exist_ok=True)
        args.out_report.write_text(
            json.dumps(
                {
                    "summary": summary,
                    "rows": audit_rows,
                    "conflicts": conflicts,
                },
                indent=1,
            )
            + "\n",
            encoding="utf-8",
        )
    if args.out_markdown:
        args.out_markdown.parent.mkdir(parents=True, exist_ok=True)
        args.out_markdown.write_text(
            render_import_markdown(audit_rows, summary, conflicts),
            encoding="utf-8",
        )

    print(render_import_markdown(audit_rows, summary, conflicts))
    if summary["duplicates"]:
        print(
            "ERROR: duplicate episode_id detected; conflicting records "
            "retained for audit and excluded from the denominators."
        )
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
