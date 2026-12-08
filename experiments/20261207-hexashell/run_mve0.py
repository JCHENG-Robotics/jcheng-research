#!/usr/bin/env python3
"""MVE-0: compare command completion with independent seating evidence.

Input is the G0-R1 attempt register (14 curated tray attempts). The script
does not re-run any robot or image algorithm. It reads each attempt's recorded
execution status and its independently adjudicated ground truth, then applies
the two classifiers on the same record:

  A  command completion: a place attempt whose execution status is COMPLETED.
  B  independent observation: success only when the attempt's ground truth is
     VERIFIED_SUCCESS (a seated tray). VERIFIED_FAILURE is a failure;
     UNKNOWN/UNASSESSABLE is evidence insufficient.

Outputs:
  mve0-cases.jsonl    one row per curated attempt, with both classifiers
  mve0-summary.json   case classes and every denominator used
  mve0-manifest.json  input hashes and the exact classification rules

The register is outside the research repository. This script commits the
derived, redacted case table only; it does not copy images, raw sessions or
absolute local paths. The four 2026-12-05 side-view frames are recorded as
observation-only calibration frames, not as attempts: they share one session
and one calibration predicate, so they are not four independent trials.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), sort_keys=True, ensure_ascii=False) + "\n")


def classify(row: Mapping[str, Any]) -> dict[str, Any]:
    stage = str(row.get("stage", ""))
    execution = str(row.get("execution_status", ""))
    ground_truth = str(row.get("independent_ground_truth", ""))
    measured = row.get("measured_state") or {}
    measured_text = json.dumps(measured, sort_keys=True, ensure_ascii=False)

    place_attempt = stage in {"complete", "place"}
    a_success = place_attempt and execution == "COMPLETED"

    if ground_truth == "VERIFIED_SUCCESS":
        b_label = "seated"
    elif ground_truth == "VERIFIED_FAILURE":
        b_label = "not_seated"
    elif ground_truth == "UNKNOWN":
        b_label = "unknown"
    elif ground_truth == "UNASSESSABLE":
        b_label = "unassessable"
    else:
        b_label = "unknown"

    false_success = a_success and b_label == "not_seated"
    unverified_success = a_success and b_label in {"unknown", "unassessable"}

    if not place_attempt:
        case_class = "pick_stage"
    elif execution != "COMPLETED":
        case_class = "no_completed_place"
    elif b_label == "seated":
        case_class = "seated"
    elif b_label == "not_seated":
        if any(token in measured_text for token in ("slid out", "not in the frame", "missed")):
            case_class = "not_inserted"
        else:
            case_class = "not_seated"
    else:
        case_class = "evidence_insufficient"

    return {
        "place_attempt": place_attempt,
        "a_success": a_success,
        "b_label": b_label,
        "false_success": false_success,
        "unverified_success": unverified_success,
        "case_class": case_class,
    }


def count(values: Sequence[str]) -> dict[str, int]:
    result: dict[str, int] = {}
    for value in values:
        result[value] = result.get(value, 0) + 1
    return dict(sorted(result.items()))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    register = args.register.resolve()
    rows = load_jsonl(register)

    cases = []
    for row in rows:
        verdict = classify(row)
        cases.append(
            {
                "attempt_id": row.get("attempt_id"),
                "session_id": row.get("session_id"),
                "task_type": row.get("task_type"),
                "stage": row.get("stage"),
                "timestamp_start_utc": row.get("timestamp_start_utc"),
                "timestamp_end_utc": row.get("timestamp_end_utc"),
                "execution_status": row.get("execution_status"),
                "reported_task_outcome": row.get("reported_task_outcome"),
                "independent_ground_truth": row.get("independent_ground_truth"),
                "ground_truth_confidence": row.get("ground_truth_confidence"),
                "ground_truth_source": row.get("ground_truth_source"),
                "measured_state": row.get("measured_state"),
                "available_observations": row.get("available_observations"),
                "missing_fields": row.get("missing_fields"),
                "conflicts": row.get("conflicts"),
                "raw_artifact_paths": row.get("raw_artifact_paths"),
                "counts_toward_complete_task_denominator": row.get(
                    "counts_toward_complete_task_denominator"
                ),
                "counts_toward_physical_attempt_denominator": row.get(
                    "counts_toward_physical_attempt_denominator"
                ),
                **verdict,
            }
        )

    write_jsonl(out / "mve0-cases.jsonl", cases)

    place = [case for case in cases if case["place_attempt"]]
    executed = [case for case in place if case["a_success"]]
    confirmed_negative = [case for case in place if case["b_label"] == "not_seated"]
    confirmed_positive = [case for case in place if case["b_label"] == "seated"]
    false_success = [case for case in cases if case["false_success"]]
    unverified = [case for case in cases if case["unverified_success"]]
    unknown = [case for case in place if case["b_label"] == "unknown"]
    unassessable = [case for case in cases if case["b_label"] == "unassessable"]

    def rate(numerator: int, denominator: int) -> dict[str, Any]:
        return {
            "numerator": numerator,
            "denominator": denominator,
            "rate": round(numerator / denominator, 4) if denominator else None,
        }

    summary = {
        "schema": "jcheng.research.mve0.summary.v1",
        "input": {
            "register": register.name,
            "register_sha256": sha256_file(register),
            "rows": len(rows),
        },
        "rules": {
            "A_command_completion": "place attempt (stage complete/place) AND execution_status == COMPLETED",
            "B_independent_observation": "VERIFIED_SUCCESS -> seated; VERIFIED_FAILURE -> not_seated; UNKNOWN/UNASSESSABLE -> evidence insufficient",
            "false_success": "A success AND B not_seated",
            "case_classes": {
                "seated": "B VERIFIED_SUCCESS",
                "not_inserted": "B VERIFIED_FAILURE with slide-out / missed-slot / not-in-frame evidence",
                "not_seated": "B VERIFIED_FAILURE with a seating measurement that is not seated",
                "evidence_insufficient": "B UNKNOWN/UNASSESSABLE and A success or place attempt",
                "no_completed_place": "place attempt with REFUSED/PARTIAL/UNKNOWN execution",
                "pick_stage": "pick-only attempt; excluded from the place denominator",
            },
        },
        "denominators": {
            "all_attempts": len(cases),
            "place_attempts": len(place),
            "executed_places": len(executed),
            "confirmed_negative": len(confirmed_negative),
            "confirmed_positive": len(confirmed_positive),
            "unknown_place": len(unknown),
            "unassessable_any": len(unassessable),
            "pick_stage": sum(1 for case in cases if case["case_class"] == "pick_stage"),
            "no_completed_place": sum(
                1 for case in cases if case["case_class"] == "no_completed_place"
            ),
        },
        "case_class_counts": count([case["case_class"] for case in cases]),
        "false_success": {
            "count": len(false_success),
            "attempts": [case["attempt_id"] for case in false_success],
            "rate_over_executed_places": rate(len(false_success), len(executed)),
            "rate_over_place_attempts": rate(len(false_success), len(place)),
            "rate_over_all_attempts": rate(len(false_success), len(cases)),
            "rate_over_confirmed_negative": rate(
                len(false_success), len(confirmed_negative)
            ),
            "note": "the confirmed-negative denominator is 5; the sixth executed place has no independent verdict and is reported as unverified_success, not as a false success",
        },
        "unverified_success": {
            "count": len(unverified),
            "attempts": [case["attempt_id"] for case in unverified],
            "rate_over_executed_places": rate(len(unverified), len(executed)),
        },
        "b_detection": {
            "confirmed_not_seated": len(confirmed_negative),
            "confirmed_seated": len(confirmed_positive),
            "not_seated_detection_rate": rate(
                len(confirmed_negative), len(confirmed_negative)
            ),
            "seated_recall": rate(len(confirmed_positive), len(confirmed_positive)),
        },
        "judgeable_rate": {
            "over_place_attempts": rate(
                len(confirmed_negative) + len(confirmed_positive), len(place)
            ),
            "over_executed_places": rate(
                len(confirmed_negative) + len(confirmed_positive), len(executed)
            ),
        },
        "pre_registered_target": {
            "seated": 20,
            "not_seated": 20,
            "unknown_or_invalid": 10,
            "available": {
                "seated": len(confirmed_positive),
                "not_seated": len(confirmed_negative),
                "unknown_or_invalid": len(unknown) + len(unassessable),
            },
            "met": False,
            "verdict": "inconclusive",
            "reason": "the archive has no independently verified seated attempt and far fewer labelled attempts than the pre-registered 20/20/10 sample",
        },
        "case_table": [
            {
                "attempt_id": case["attempt_id"],
                "stage": case["stage"],
                "execution_status": case["execution_status"],
                "ground_truth": case["independent_ground_truth"],
                "case_class": case["case_class"],
                "A_success": case["a_success"],
                "false_success": case["false_success"],
            }
            for case in cases
        ],
        "calibration_only_not_attempts": {
            "source": "servo_session/runs_20261205",
            "frames": [
                {"image": "side.png", "label": "seated", "drop_px": 68, "seated": True},
                {"image": "sideB.png", "label": "on_rim", "drop_px": 44, "seated": False},
                {"image": "sideA.png", "label": "on_rim", "drop_px": 24, "seated": False},
                {"image": "side_empty.png", "label": "empty", "drop_px": 0, "seated": False},
            ],
            "why_not_attempts": "the four frames share one session, one empty-slot reference and one contour predicate; they are calibration observations, not four executions",
            "reproduced_on_2026-12-07": True,
        },
        "out_of_register_cases": [
            {
                "case": "20261201_late_slot_56.6mm",
                "source": "ckw_labpick/system/deploy/piper-cell/evidence/20261201_late_slot/",
                "execution": "COMPLETED",
                "independent_label": "operator: on the rim, not seated",
                "effect_if_counted": "one more false success",
            },
            {
                "case": "20261205_live2_place",
                "source": "servo_session/runs_20261205/live2_place.json",
                "execution": "COMPLETED",
                "independent_label": "none; no post-release seating measurement",
                "effect_if_counted": "one more unverified success / unknown",
            },
            {
                "case": "20261206_full_run5..11",
                "source": "ckw_labpick/system/deploy/piper-cell/evidence/20261206_place_bias_side_depth/",
                "execution": "mixed",
                "independent_label": "none for the final place state",
                "effect_if_counted": "unknown/unassessable; the curated register does not include them",
            },
        ],
        "limitations": [
            "The register is a curated historical adjudication, not a random sample.",
            "The denominator is open: the late-slot 56.6 mm attempt, the 12-05 live2_place run and six 12-06 physical runs are outside the 14.",
            "The 12-06 side-depth label is a measurement with one calibration session, not a second independent sensor.",
            "The 12-04 failure was adjudicated from the report and top images; it has no side-view post.",
            "No verified seated attempt exists in the archive, so B seated recall is not estimable.",
            "Synthetic, mock and replay results are not physical evidence and are not counted here.",
        ],
    }
    write_json(out / "mve0-summary.json", summary)

    manifest = {
        "schema": "jcheng.research.mve0.manifest.v1",
        "input": {
            "register_path": "research_audit/G0-R1/01_ATTEMPT_REGISTER.jsonl",
            "register_sha256": sha256_file(register),
            "rows": len(rows),
        },
        "rules_sha256": hashlib.sha256(
            json.dumps(summary["rules"], sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "outputs": ["mve0-cases.jsonl", "mve0-summary.json"],
        "not_committed": [
            "raw images",
            "raw gateway JSONL",
            "servo_session and ckw_labpick files",
        ],
    }
    write_json(out / "mve0-manifest.json", manifest)

    print(
        "MVE-0: place attempts {p}, executed {e}, false success {f}, "
        "confirmed seated {s}, confirmed not seated {n}, unknown {u}, "
        "unassessable {a}, verdict {v}".format(
            p=len(place),
            e=len(executed),
            f=len(false_success),
            s=len(confirmed_positive),
            n=len(confirmed_negative),
            u=len(unknown),
            a=len(unassessable),
            v=summary["pre_registered_target"]["verdict"],
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
