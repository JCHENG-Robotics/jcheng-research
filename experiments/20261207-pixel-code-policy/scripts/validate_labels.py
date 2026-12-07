#!/usr/bin/env python3
"""Validate an independent retention label manifest (read-only).

The manifest is the next-batch acceptance entry for the PixelCodePolicy
retention MVE. The validator checks the identifiers, the object and session
bindings, the video hash, the calibration version and the observation window,
then counts qualified, unresolvable, missing-label and rejected trials.

Two time facts are kept separate and are never inferred from each other:

- ``imported_frame_state_skew_ms`` is a per-line property of the imported
  file (0.0 is common and is not evidence of camera-bus synchronization);
- ``camera_bus_sync`` is the measured camera-to-bus synchronization. A missing
  measurement makes the trial unresolvable, not accepted.

The validator does not label a trial, does not open a video, does not write
into the manifest and does not run any robot or DDS path. The public
repository receives aggregate reports only; per-trial details (and labels)
stay local until scoring.

Usage:

    python3 -I scripts/validate_labels.py --manifest <manifest.json> \
        --root <authorized-data-root> --check-files \
        --gate feasibility --out data/label_acceptance.json

    python3 -I scripts/validate_labels.py --self-test \
        --out data/label_acceptance.selftest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

SCHEMA = "jcheng.pcp_retention_label_manifest.v1"
LABELS = ("held", "slipped", "lost-or-empty", "unresolvable")
NEGATIVE_LABELS = ("slipped", "lost-or-empty")
NEGATIVE_KINDS = ("slip", "empty_close", "not_lifted", "other")
SPLITS = ("dev", "val", "holdout")
REJECTION_CODES = ("occlusion", "stale", "out_of_order", "wrong_target", "dropped_frames")
PLACE_OUTCOMES = ("seated", "not_seated", "not_attempted", "unknown")
SHA_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
LEAD_S = 0.5
TRAIL_S = 1.0
ZERO_FALSE_ALPHA = 0.05


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _sha_ok(value: Any) -> bool:
    return isinstance(value, str) and bool(SHA_RE.match(value))


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def _status(reject: list[str], missing: list[str], unresolvable: list[str], label: str | None) -> str:
    if reject:
        return "rejected"
    if missing:
        return "missing_label"
    if unresolvable:
        return "unresolvable"
    if label == "unresolvable":
        return "unresolvable"
    return "qualified"


def _validate_session(name: str, session: Any) -> list[str]:
    problems = []
    if not isinstance(session, dict):
        return [f"session_not_object:{name}"]
    if session.get("split") not in SPLITS:
        problems.append(f"session_split_invalid:{name}")
    if not isinstance(session.get("calibration_id"), str) or not session["calibration_id"]:
        problems.append(f"session_calibration_id_missing:{name}")
    if not _sha_ok(session.get("calibration_sha256")):
        problems.append(f"session_calibration_hash_invalid:{name}")
    return problems


def _window_check(label: str | None, window: dict, reject: list[str], unresolvable: list[str]) -> None:
    close_s = window.get("close_s")
    lift_s = window.get("lift_s")
    release_s = window.get("release_s")
    slip_s = window.get("slip_s")
    duration_s = window.get("clip_duration_s")

    if not _is_number(close_s) or close_s < 0:
        reject.append("window_close_invalid")
        return
    if not _is_number(duration_s) or duration_s <= 0:
        reject.append("window_duration_invalid")
        return
    if close_s < LEAD_S:
        unresolvable.append("window_lead_short")
    if release_s is not None and (not _is_number(release_s) or release_s > duration_s):
        reject.append("window_release_invalid")

    if label in (None, "unresolvable"):
        return

    if label in ("held", "slipped"):
        if not _is_number(lift_s) or lift_s <= close_s:
            reject.append("window_lift_invalid")
            return
        if not _is_number(release_s) or release_s < lift_s:
            reject.append("window_release_invalid")
            return
        if duration_s < lift_s + TRAIL_S:
            unresolvable.append("window_trail_short")
    elif label == "lost-or-empty":
        if lift_s is not None:
            if not _is_number(lift_s) or lift_s <= close_s:
                reject.append("window_lift_invalid")
                return
            if not _is_number(release_s) or release_s < lift_s:
                reject.append("window_release_invalid")
                return
            if duration_s < lift_s + TRAIL_S:
                unresolvable.append("window_trail_short")
        elif duration_s < close_s + TRAIL_S:
            unresolvable.append("window_trail_short")

    if label == "slipped":
        if not _is_number(slip_s):
            reject.append("slip_time_missing")
        elif not (_is_number(lift_s) and lift_s <= slip_s <= release_s):
            reject.append("slip_time_out_of_window")
    elif slip_s is not None:
        reject.append("unexpected_slip_time")


def _validate_trial(
    trial: Any,
    sessions: dict,
    duplicate_ids: set[str],
    root: Path,
    check_files: bool,
) -> dict:
    reject: list[str] = []
    missing: list[str] = []
    unresolvable: list[str] = []
    row: dict = {
        "trial_id": None,
        "session_id": None,
        "split": None,
        "label": None,
        "negative_kind": None,
        "status": "rejected",
        "reasons": [],
        "place_outcome": None,
        "camera_bus_sync": None,
        "imported_skew": None,
    }
    if not isinstance(trial, dict):
        row["reasons"] = ["trial_not_object"]
        return row

    trial_id = trial.get("trial_id")
    session_id = trial.get("session_id")
    row["trial_id"] = trial_id if isinstance(trial_id, str) else None
    row["session_id"] = session_id if isinstance(session_id, str) else None
    label = trial.get("label")
    row["label"] = label if isinstance(label, str) or label is None else None
    negative_kind = trial.get("negative_kind")
    row["negative_kind"] = negative_kind if isinstance(negative_kind, str) else None
    place_outcome = trial.get("place_outcome")
    row["place_outcome"] = place_outcome if isinstance(place_outcome, str) else None

    if not isinstance(trial_id, str) or not trial_id:
        reject.append("trial_id_missing")
    if not isinstance(session_id, str) or session_id not in sessions:
        reject.append("session_unknown")
    else:
        row["split"] = sessions[session_id].get("split")
    if not isinstance(trial.get("object_id"), str) or not trial["object_id"]:
        reject.append("object_id_missing")
    if not _is_number(trial.get("object_width_mm")) or trial["object_width_mm"] <= 0:
        reject.append("object_width_invalid")
    if not isinstance(trial.get("video_path"), str) or not trial["video_path"]:
        reject.append("video_path_missing")
    else:
        rel = Path(trial["video_path"])
        if rel.is_absolute() or ".." in rel.parts:
            reject.append("video_path_not_relative")
    if not _sha_ok(trial.get("video_sha256")):
        reject.append("video_hash_invalid")
    if not _is_int(trial.get("frames")) or trial["frames"] < 1:
        reject.append("frames_invalid")
    if not _is_number(trial.get("fps")) or trial["fps"] <= 0:
        reject.append("fps_invalid")
    if not isinstance(trial.get("calibration_id"), str) or not trial["calibration_id"]:
        reject.append("calibration_id_missing")
    elif isinstance(session_id, str) and session_id in sessions:
        expected = sessions[session_id].get("calibration_id")
        if trial["calibration_id"] != expected:
            reject.append("calibration_mismatch")
    if place_outcome not in PLACE_OUTCOMES:
        reject.append("place_outcome_invalid")

    window = trial.get("window")
    if not isinstance(window, dict):
        reject.append("window_missing")
    else:
        _window_check(label if label in LABELS else None, window, reject, unresolvable)

    time_quality = trial.get("time_quality")
    if not isinstance(time_quality, dict):
        reject.append("time_quality_missing")
    else:
        imported = time_quality.get("imported_frame_state_skew_ms")
        if imported is None:
            unresolvable.append("imported_skew_missing")
            row["imported_skew"] = "missing"
        elif not _is_number(imported) or imported < 0:
            reject.append("imported_skew_invalid")
        else:
            row["imported_skew"] = imported

        sync = time_quality.get("camera_bus_sync")
        if not isinstance(sync, dict):
            reject.append("camera_bus_sync_missing_field")
        elif sync.get("status") == "missing":
            unresolvable.append("time_alignment_missing")
            row["camera_bus_sync"] = "missing"
        elif sync.get("status") != "measured":
            reject.append("camera_bus_sync_status_invalid")
        else:
            row["camera_bus_sync"] = "measured"
            if not isinstance(sync.get("method"), str) or not sync["method"]:
                reject.append("camera_bus_sync_method_missing")
            if not _is_number(sync.get("value_ms")) or sync["value_ms"] < 0:
                reject.append("camera_bus_sync_value_invalid")

    rejections = trial.get("rejections", [])
    if not isinstance(rejections, list):
        reject.append("rejections_invalid")
    else:
        for item in rejections:
            if not isinstance(item, dict) or item.get("code") not in REJECTION_CODES:
                reject.append("rejection_code_invalid")
                continue
            if not _is_number(item.get("start_s")) or not _is_number(item.get("end_s")):
                reject.append("rejection_time_invalid")
            if not isinstance(item.get("handled"), bool):
                reject.append("rejection_handled_invalid")
            elif not item["handled"]:
                unresolvable.append(f"rejection_unresolved:{item['code']}")

    if isinstance(trial_id, str) and trial_id in duplicate_ids:
        reject.append("duplicate_trial_id")

    if label is None:
        missing.append("label_missing")
    elif label not in LABELS:
        reject.append("label_unknown")
    else:
        if trial.get("label_source") != "independent":
            missing.append("label_not_independent")
        if not isinstance(trial.get("labeler"), str) or not trial["labeler"]:
            missing.append("labeler_missing")
        if not isinstance(trial.get("label_evidence"), str) or not trial["label_evidence"]:
            missing.append("label_evidence_missing")
        confidence = trial.get("label_confidence")
        if confidence is None:
            missing.append("label_confidence_missing")
        elif not _is_number(confidence) or not 0.0 <= confidence <= 1.0:
            reject.append("label_confidence_invalid")
        if label in NEGATIVE_LABELS:
            if negative_kind not in NEGATIVE_KINDS:
                unresolvable.append("negative_kind_missing")
            elif label == "slipped" and negative_kind != "slip":
                reject.append("negative_kind_mismatch")
            elif label == "lost-or-empty" and negative_kind == "slip":
                reject.append("negative_kind_mismatch")
        elif negative_kind is not None:
            reject.append("negative_kind_unexpected")

    if check_files and not reject:
        try:
            base = root.resolve()
            path = (base / Path(trial["video_path"])).resolve()
            if not path.is_relative_to(base):
                reject.append("video_path_escapes_root")
            elif not path.is_file():
                reject.append("video_missing")
            elif _file_sha256(path) != trial["video_sha256"]:
                reject.append("video_hash_mismatch")
        except OSError as error:
            reject.append(f"video_read_error:{type(error).__name__}")

    row["status"] = _status(reject, missing, unresolvable, label)
    row["reasons"] = sorted(set(reject + missing + unresolvable))
    return row


def _gate_rows(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row["status"] == "qualified"]


def evaluate_gate(mode: str, rows: list[dict]) -> dict:
    qualified = _gate_rows(rows)
    positives = [row for row in qualified if row["label"] == "held"]
    negatives = [row for row in qualified if row["label"] in NEGATIVE_LABELS]
    sessions = {row["session_id"] for row in positives + negatives}
    kinds = Counter(row["negative_kind"] for row in negatives)
    reasons: list[str] = []
    warnings: list[str] = []

    if mode == "feasibility":
        if len(positives) < 10:
            reasons.append("positives_lt_10")
        if len(negatives) < 10:
            reasons.append("negatives_lt_10")
        if len(sessions) < 2:
            reasons.append("sessions_lt_2")
        if kinds["slip"] < 2:
            reasons.append("slip_lt_2")
        if kinds["empty_close"] + kinds["not_lifted"] < 2:
            reasons.append("empty_or_not_lifted_lt_2")
        selected = qualified
    elif mode == "confirmation":
        selected = [row for row in qualified if row["split"] == "holdout"]
        positives = [row for row in selected if row["label"] == "held"]
        negatives = [row for row in selected if row["label"] in NEGATIVE_LABELS]
        sessions = {row["session_id"] for row in positives + negatives}
        kinds = Counter(row["negative_kind"] for row in negatives)
        if len(positives) < 30:
            reasons.append("holdout_positives_lt_30")
        if len(negatives) < 60:
            reasons.append("holdout_negatives_lt_60")
        if kinds["slip"] < 20:
            warnings.append("holdout_slip_lt_20")
        if kinds["empty_close"] < 20:
            warnings.append("holdout_empty_close_lt_20")
        if kinds["not_lifted"] < 10:
            warnings.append("holdout_not_lifted_lt_10")
    else:
        raise ValueError(f"unknown gate mode: {mode}")

    bound = None
    if negatives:
        bound = round(1.0 - ZERO_FALSE_ALPHA ** (1.0 / len(negatives)), 4)
    return {
        "mode": mode,
        "passed": not reasons,
        "reasons": reasons,
        "warnings": warnings,
        "positives": len(positives),
        "negatives": len(negatives),
        "sessions": len(sessions),
        "negative_subtypes": dict(sorted(kinds.items())),
        "zero_false_upper_bound": bound,
        "bound_note": (
            "One-sided 95% binomial upper bound for zero false confirmations; "
            "trial correlation weakens it."
        ),
    }


def validate_manifest(
    data: Any,
    manifest_path: Path,
    root: Path,
    check_files: bool,
    gate: str | None,
    details: bool,
) -> dict:
    fatal: list[str] = []
    if not isinstance(data, dict):
        fatal.append("manifest_not_object")
        data = {}
    if data.get("schema") != SCHEMA:
        fatal.append("schema_invalid")
    for key in ("dataset_id", "frozen_at"):
        if not isinstance(data.get(key), str) or not data[key]:
            fatal.append(f"{key}_missing")

    sessions_raw = data.get("sessions")
    sessions: dict[str, dict] = {}
    if not isinstance(sessions_raw, dict) or not sessions_raw:
        fatal.append("sessions_missing")
    else:
        for name, session in sessions_raw.items():
            problems = _validate_session(name, session)
            if problems:
                fatal.extend(problems)
            if isinstance(session, dict):
                sessions[name] = session

    trials = data.get("trials")
    if not isinstance(trials, list) or not trials:
        fatal.append("trials_missing")
        trials = []

    counts_ids = Counter(
        trial.get("trial_id")
        for trial in trials
        if isinstance(trial, dict) and isinstance(trial.get("trial_id"), str)
    )
    duplicate_ids = {trial_id for trial_id, count in counts_ids.items() if count > 1}

    rows = [
        _validate_trial(trial, sessions, duplicate_ids, root, check_files)
        for trial in trials
    ]

    status_counts = Counter(row["status"] for row in rows)
    label_counts = Counter(
        row["label"] if row["label"] in LABELS else ("invalid" if row["label"] else "missing")
        for row in rows
    )
    qualified = _gate_rows(rows)
    split_counts: dict[str, Counter] = {}
    for row in qualified:
        split_counts.setdefault(row["split"] or "unknown", Counter())[row["label"]] += 1

    qualified_sessions = {row["session_id"] for row in qualified if row["session_id"]}
    time_counts = Counter(
        row["camera_bus_sync"] for row in rows if row["camera_bus_sync"] in ("measured", "missing")
    )
    imported_counts = Counter(
        "missing" if row["imported_skew"] == "missing" else "present"
        for row in rows
        if row["imported_skew"] is not None
    )
    place_counts = Counter(row["place_outcome"] for row in rows if row["place_outcome"])
    held_with_place_failure = sum(
        1
        for row in qualified
        if row["label"] == "held" and row["place_outcome"] == "not_seated"
    )
    rejection_counter: Counter = Counter()
    for row in rows:
        for reason in row["reasons"]:
            if reason.startswith("rejection_unresolved:"):
                rejection_counter[reason.split(":", 1)[1]] += 1

    report = {
        "schema": "jcheng.pcp_retention_label_acceptance.v1",
        "read_only": True,
        "synthetic": False,
        "manifest_sha256": _file_sha256(manifest_path),
        "dataset_id": data.get("dataset_id"),
        "frozen_at": data.get("frozen_at"),
        "fatal": sorted(set(fatal)),
        "counts": {
            "trials": len(rows),
            "qualified": status_counts["qualified"],
            "unresolvable": status_counts["unresolvable"],
            "missing_label": status_counts["missing_label"],
            "rejected": status_counts["rejected"],
        },
        "labels": dict(sorted(label_counts.items())),
        "splits": {
            split: dict(sorted(counts.items()))
            for split, counts in sorted(split_counts.items())
        },
        "sessions": {
            "count": len(sessions),
            "qualified": len(qualified_sessions),
        },
        "time_quality": {
            "camera_bus_sync_measured": time_counts["measured"],
            "camera_bus_sync_missing": time_counts["missing"],
            "imported_skew_present": imported_counts["present"],
            "imported_skew_missing": imported_counts["missing"],
        },
        "place_outcome": dict(sorted(place_counts.items())),
        "held_with_place_failure": held_with_place_failure,
        "duplicates": {
            "trial_ids": len(duplicate_ids),
            "rows": sum(count for trial_id, count in counts_ids.items() if trial_id in duplicate_ids),
        },
        "rejections": dict(sorted(rejection_counter.items())),
        "gate": evaluate_gate(gate, rows) if gate else None,
    }
    if details:
        report["trials"] = [
            {
                "trial_id": row["trial_id"],
                "session_id": row["session_id"],
                "split": row["split"],
                "status": row["status"],
                "label": row["label"],
                "negative_kind": row["negative_kind"],
                "reasons": row["reasons"],
            }
            for row in rows
        ]
    if fatal:
        if report["gate"] is not None:
            report["gate"]["passed"] = False
            report["gate"]["reasons"] = sorted(set(report["gate"]["reasons"] + ["manifest_fatal"]))
    return report


# ---------------------------------------------------------------------------
# Self-test: synthetic fixtures only. No real video, label or robot.


def _self_test_manifest(root: Path) -> Path:
    videos = root / "videos"
    videos.mkdir()

    def video(name: str, payload: bytes) -> str:
        path = videos / name
        path.write_bytes(payload)
        return "sha256:" + hashlib.sha256(payload).hexdigest()

    def trial(trial_id: str, label: str | None, **over: Any) -> dict:
        base = {
            "trial_id": trial_id,
            "session_id": "S-dev",
            "object_id": "tray-128x86",
            "object_width_mm": 86.0,
            "video_path": f"videos/{trial_id}.bin",
            "video_sha256": video(f"{trial_id}.bin", trial_id.encode()),
            "frames": 300,
            "fps": 30.0,
            "window": {
                "close_s": 0.6,
                "lift_s": 1.0,
                "release_s": 4.0,
                "slip_s": 2.5 if label == "slipped" else None,
                "clip_duration_s": 5.0,
            },
            "time_quality": {
                "imported_frame_state_skew_ms": 0.0,
                "camera_bus_sync": {
                    "status": "measured",
                    "method": "hardware-trigger",
                    "value_ms": 0.2,
                },
            },
            "calibration_id": "cal-dev",
            "label": label,
            "label_confidence": 0.95 if label else None,
            "label_source": "independent" if label else None,
            "labeler": "L1" if label else None,
            "label_evidence": "side-view video" if label else None,
            "negative_kind": (
                "slip" if label == "slipped"
                else "empty_close" if label == "lost-or-empty"
                else None
            ),
            "place_outcome": "not_attempted",
            "rejections": [],
        }
        base.update(over)
        return base

    trials = [
        trial("T-held", "held"),
        trial("T-slip", "slipped"),
        trial("T-missing", None),
        trial("T-dup", "held"),
        trial("T-dup", "held"),
        trial(
            "T-nosync",
            "held",
            time_quality={
                "imported_frame_state_skew_ms": 0.0,
                "camera_bus_sync": {"status": "missing", "method": None, "value_ms": None},
            },
        ),
        trial("T-cal", "held", calibration_id="cal-other"),
        trial("T-window", "held", window={"close_s": 0.6, "lift_s": 0.4, "release_s": 4.0, "slip_s": None, "clip_duration_s": 5.0}),
        trial("T-place", "held", place_outcome="not_seated"),
        trial("T-badhash", "held", video_sha256="sha256:" + "0" * 64),
    ]
    manifest = {
        "schema": SCHEMA,
        "dataset_id": "selftest",
        "frozen_at": "2026-12-07T00:00:00Z",
        "sessions": {
            "S-dev": {
                "split": "dev",
                "calibration_id": "cal-dev",
                "calibration_sha256": "sha256:" + "a" * 64,
            },
            "S-val": {
                "split": "val",
                "calibration_id": "cal-val",
                "calibration_sha256": "sha256:" + "b" * 64,
            },
        },
        "trials": trials,
    }
    path = root / "manifest.json"
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return path


def run_self_test() -> dict:
    with tempfile.TemporaryDirectory(prefix="pcp-label-selftest-") as tmp:
        root = Path(tmp)
        path = _self_test_manifest(root)
        data = json.loads(path.read_text(encoding="utf-8"))
        report = validate_manifest(data, path, root, True, "feasibility", True)

    expected = {
        "trials": 10,
        "qualified": 3,
        "unresolvable": 1,
        "missing_label": 1,
        "rejected": 5,
    }
    assert report["counts"] == expected, report["counts"]
    assert report["held_with_place_failure"] == 1
    assert report["time_quality"]["camera_bus_sync_missing"] == 1
    assert report["duplicates"] == {"trial_ids": 1, "rows": 2}
    reasons = {
        row["trial_id"]: row["reasons"] for row in report["trials"] if row["trial_id"]
    }
    assert "duplicate_trial_id" in reasons["T-dup"]
    assert "calibration_mismatch" in reasons["T-cal"]
    assert "window_lift_invalid" in reasons["T-window"]
    assert "time_alignment_missing" in reasons["T-nosync"]
    assert "video_hash_mismatch" in reasons["T-badhash"]
    assert report["gate"] is not None and not report["gate"]["passed"]

    def row(label: str, kind: str | None, split: str = "dev", session: str = "S-dev") -> dict:
        return {
            "status": "qualified",
            "label": label,
            "negative_kind": kind,
            "split": split,
            "session_id": session,
        }

    feasible = [
        row("held", None, session="S-dev" if index < 5 else "S-val")
        for index in range(10)
    ]
    feasible += [
        row("slipped", "slip", session="S-dev" if index < 2 else "S-val")
        for index in range(4)
    ]
    feasible += [
        row("lost-or-empty", "empty_close", session="S-dev" if index < 2 else "S-val")
        for index in range(4)
    ]
    feasible += [
        row("lost-or-empty", "not_lifted", session="S-dev" if index < 1 else "S-val")
        for index in range(2)
    ]
    assert evaluate_gate("feasibility", feasible)["passed"]

    short = [row("held", None) for _ in range(9)] + feasible[10:]
    assert not evaluate_gate("feasibility", short)["passed"]

    holdout = [row("held", None, "holdout", "S-holdout") for _ in range(30)]
    holdout += [row("slipped", "slip", "holdout", "S-holdout") for _ in range(30)]
    holdout += [row("lost-or-empty", "empty_close", "holdout", "S-holdout") for _ in range(30)]
    confirmation = evaluate_gate("confirmation", holdout)
    assert confirmation["passed"], confirmation
    assert abs(confirmation["zero_false_upper_bound"] - 0.0487) < 0.0002

    report["synthetic"] = True
    report["self_test"] = {
        "cases": [
            "valid held + slipped + held_with_place_failure counted",
            "missing label counted",
            "duplicate trial IDs rejected",
            "missing camera-bus sync unresolvable",
            "calibration mismatch rejected",
            "invalid window rejected",
            "bad video hash rejected",
            "feasibility 10+10 passes / 9+10 fails",
            "confirmation 30+60 passes; zero-false bound 4.87%",
        ],
        "passed": True,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--check-files", action="store_true")
    parser.add_argument("--gate", choices=("feasibility", "confirmation"))
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    if args.self_test:
        report = run_self_test()
        text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text + "\n", encoding="utf-8")
        print(
            "self-test OK: counts={counts} gate={gate}".format(
                counts=report["counts"],
                gate=report["gate"],
            )
        )
        return 0

    if args.manifest is None:
        parser.error("--manifest or --self-test is required")
    if args.gate and not args.check_files:
        parser.error("--gate requires --check-files; an unverified video hash cannot qualify")

    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"cannot read manifest: {error}", file=sys.stderr)
        return 2

    root = args.root or args.manifest.parent
    report = validate_manifest(
        data,
        args.manifest,
        root,
        args.check_files,
        args.gate,
        args.details,
    )
    text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(
        "counts={counts} labels={labels} time={time_quality} gate={gate}".format(
            counts=report["counts"],
            labels=report["labels"],
            time_quality=report["time_quality"],
            gate=report["gate"],
        )
    )
    if report["fatal"]:
        print(f"fatal: {report['fatal']}", file=sys.stderr)
        return 2
    if report["gate"] is not None and not report["gate"]["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
