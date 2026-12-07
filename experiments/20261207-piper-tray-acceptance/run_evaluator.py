#!/usr/bin/env python3
"""MVE-0 evaluator for the PiPER X tray station.

Reads frozen predictions and separately frozen reference labels. It never
reads the observation manifest. Scoring is per unique trial, not per row:
duplicate observations of one trial are aggregated before a denominator is
formed.

Physical metrics:
  confirmed negative denominator = unique trials with an independent
    not_seated label (the false-positive denominator)
  confirmed positive denominator = unique trials with an independent seated
    label (the seated-recall denominator)
  UNKNOWN and judgeable rate are reported separately.
  A zero denominator yields "not estimable", never 0% or 100%.

Non-physical groups:
  dev_calibration, invalid_observation, synthetic_branch and not_applicable are
  reported separately and never enter the physical denominators.

Outputs: data/evaluation.jsonl, data/summary.json, data/sampling-manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), sort_keys=True, ensure_ascii=False) + "\n")


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def rate(numerator: int, denominator: int) -> dict[str, Any]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": round(numerator / denominator, 4) if denominator else None,
        "status": "estimated" if denominator else "not_estimable",
    }


def aggregate_trials(predictions: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    by_trial: dict[str, list[Mapping[str, Any]]] = {}
    for item in predictions:
        by_trial.setdefault(str(item["trial_id"]), []).append(item)
    trials = []
    for trial, items in sorted(by_trial.items()):
        first = items[0]
        validator = first.get("validator") or {}
        predictions_seen = {str(item["prediction"]) for item in items}
        prediction = (
            next(iter(predictions_seen))
            if len(predictions_seen) == 1
            else "unknown"
        )
        reasons: set[str] = set()
        for item in items:
            reasons.update(item.get("unknown_reasons") or [])
        trials.append(
            {
                "trial_id": trial,
                "group": first.get("group"),
                "execution_status": first.get("execution_status"),
                "observation_count": len(items),
                "prediction": prediction,
                "validator_verdict": (validator.get("skill") or {}).get("verdict"),
                "skill_only_prediction": validator.get("skill_only_prediction"),
                "vertical_assessed": validator.get("vertical_assessed"),
                "vertical_pass": validator.get("vertical_pass"),
                "lateral_assessed": validator.get("lateral_assessed"),
                "lateral_pass": validator.get("lateral_pass"),
                "lateral_dy_mm": validator.get("lateral_dy_mm"),
                "lateral_tolerance_mm": validator.get("lateral_tolerance_mm"),
                "unknown_reasons": sorted(reasons),
                "capture_time_utc": first.get("capture_time_utc"),
                "capture_time_source": first.get("capture_time_source"),
                "clock_domain": first.get("clock_domain"),
                "clock_comparable": first.get("clock_comparable"),
                "observation_age_ms": first.get("observation_age_ms"),
                "link_status": first.get("link_status"),
                "freshness": first.get("freshness"),
            }
        )
    return trials


def physical_outcome(prediction: str, reference: str | None) -> str:
    if reference == "seated":
        return {
            "seated": "true_positive",
            "not_seated": "false_negative",
            "unknown": "abstain",
        }.get(prediction, "not_scored")
    if reference == "not_seated":
        return {
            "not_seated": "true_negative",
            "seated": "false_positive",
            "unknown": "abstain",
        }.get(prediction, "not_scored")
    return "not_scored"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--references", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    args = parser.parse_args(argv)

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    trials = aggregate_trials(load_jsonl(args.predictions))
    refs = json.loads(args.references.read_text(encoding="utf-8"))["references"]

    evaluation = []
    for trial in trials:
        ref = refs.get(trial["trial_id"], {})
        label = ref.get("label")
        scored = bool(ref.get("scored", False))
        group = trial["group"]
        if group == "dev_calibration":
            outcome = (
                "dev_match"
                if trial["validator_verdict"] == label
                else "dev_mismatch"
            )
        elif group == "invalid_observation":
            outcome = (
                "invalid_refused"
                if trial["prediction"] == "unknown"
                else "invalid_leaked"
            )
        elif group == "synthetic_branch":
            outcome = (
                "branch_match"
                if trial["prediction"] == label
                else "branch_mismatch"
            )
        elif group == "not_applicable":
            outcome = "not_applicable"
        else:
            outcome = physical_outcome(trial["prediction"], label)
        skill_outcome = None
        if group in {"linked_place", "missing_observation"} and trial["skill_only_prediction"]:
            skill_outcome = physical_outcome(trial["skill_only_prediction"], label)
        evaluation.append(
            {
                **trial,
                "reference_label": label,
                "reference_scored": scored,
                "reference_source": ref.get("source"),
                "reference_confidence": ref.get("confidence"),
                "outcome": outcome,
                "skill_only_outcome": skill_outcome,
            }
        )

    write_jsonl(out / "evaluation.jsonl", evaluation)

    def group_rows(group: str) -> list[dict[str, Any]]:
        return [item for item in evaluation if item["group"] == group]

    physical = [
        item
        for item in evaluation
        if item["group"] in {"linked_place", "missing_observation"}
        and item["reference_scored"]
    ]
    confirmed_negative = [
        item for item in physical if item["reference_label"] == "not_seated"
    ]
    confirmed_positive = [
        item for item in physical if item["reference_label"] == "seated"
    ]
    scoreable = [
        item for item in confirmed_negative + confirmed_positive
        if item["group"] == "linked_place"
    ]
    missing_side = [
        item for item in confirmed_negative + confirmed_positive
        if item["group"] == "missing_observation"
    ]
    false_positive = [
        item for item in confirmed_negative if item["prediction"] == "seated"
    ]
    skill_false_positive = [
        item
        for item in confirmed_negative
        if item["skill_only_prediction"] == "seated"
    ]
    true_negative = [
        item for item in confirmed_negative if item["prediction"] == "not_seated"
    ]
    abstain = [
        item for item in confirmed_negative if item["prediction"] == "unknown"
    ]
    true_positive = [
        item for item in confirmed_positive if item["prediction"] == "seated"
    ]
    false_negative = [
        item for item in confirmed_positive if item["prediction"] == "not_seated"
    ]

    dev_rows = group_rows("dev_calibration")
    invalid_rows = group_rows("invalid_observation")
    branch_rows = group_rows("synthetic_branch")
    not_applicable = group_rows("not_applicable")
    real_invalid = [
        item for item in invalid_rows if not refs.get(item["trial_id"], {}).get("synthetic")
    ]

    summary = {
        "schema": "jcheng.research.tray.evaluation_summary.v2",
        "inputs": {
            "predictions_sha256": sha256_file(args.predictions),
            "references_sha256": sha256_file(args.references),
        },
        "groups": {
            "unique_trials": len(evaluation),
            "linked_place": len(group_rows("linked_place")),
            "missing_observation": len(group_rows("missing_observation")),
            "dev_calibration": len(dev_rows),
            "invalid_observation": len(invalid_rows),
            "synthetic_branch": len(branch_rows),
            "not_applicable": len(not_applicable),
        },
        "performance": {
            "confirmed_negative_trials": len(confirmed_negative),
            "confirmed_positive_trials": len(confirmed_positive),
            "scoreable_actual_trials": len(scoreable),
            "reference_labelled_missing_side": len(missing_side),
            "true_negative": len(true_negative),
            "false_positive": len(false_positive),
            "abstain": len(abstain),
            "true_positive": len(true_positive),
            "false_negative": len(false_negative),
            "judgeable": {
                "numerator": len(true_negative) + len(false_positive),
                "denominator": len(confirmed_negative),
                "rate": (
                    round((len(true_negative) + len(false_positive)) / len(confirmed_negative), 4)
                    if confirmed_negative
                    else None
                ),
                "status": "estimated" if confirmed_negative else "not_estimable",
            },
            "unknown_rate": {
                "numerator": len(abstain),
                "denominator": len(confirmed_negative),
                "rate": (
                    round(len(abstain) / len(confirmed_negative), 4)
                    if confirmed_negative
                    else None
                ),
                "status": "estimated" if confirmed_negative else "not_estimable",
            },
            "false_positive_rate_composed": rate(
                len(false_positive), len(confirmed_negative)
            ),
            "false_positive_rate_skill_only": rate(
                len(skill_false_positive), len(confirmed_negative)
            ),
            "seated_recall": rate(len(true_positive), len(confirmed_positive)),
            "false_negative_rate": rate(len(false_negative), len(confirmed_positive)),
            "verdict": "inconclusive",
            "verdict_reason": (
                f"no independently confirmed seated trial; only {len(scoreable)} "
                f"of {len(confirmed_negative)} confirmed negatives have a side "
                f"observation; {len(real_invalid)} real invalid observation(s)"
            ),
        },
        "sample_readiness": {
            "required": {"seated": 20, "not_seated": 20, "invalid": 10},
            "reference_ready_unique_trials": {
                "seated": len(confirmed_positive),
                "not_seated": len(confirmed_negative),
                "invalid": len(real_invalid),
            },
            "scoreable_unique_trials": {
                "seated": len([item for item in confirmed_positive if item["group"] == "linked_place"]),
                "not_seated": len([item for item in confirmed_negative if item["group"] == "linked_place"]),
                "invalid": len(real_invalid),
            },
            "synthetic_only": {
                "invalid_degradation": len(invalid_rows),
                "branch_cases": len(branch_rows),
                "note": "synthetic cases exercise code branches; they do not meet the pre-registered sample",
            },
            "met": False,
            "verdict": "not_met",
            "count_basis": "unique trial_id satisfying the pre-registration condition; synthetic cases excluded",
        },
        "dev_calibration": {
            "trials": len(dev_rows),
            "match": sum(1 for item in dev_rows if item["outcome"] == "dev_match"),
            "mismatch": sum(1 for item in dev_rows if item["outcome"] == "dev_mismatch"),
            "note": "four static frames; match compares the skill verdict, not the acceptance prediction",
        },
        "invalid_observation": {
            "unique_trials": len(invalid_rows),
            "refused": sum(1 for item in invalid_rows if item["outcome"] == "invalid_refused"),
            "leaked": sum(1 for item in invalid_rows if item["outcome"] == "invalid_leaked"),
            "real_invalid": len(real_invalid),
            "synthetic_degradation": len(invalid_rows) - len(real_invalid),
        },
        "synthetic_branch": {
            "trials": len(branch_rows),
            "match": sum(1 for item in branch_rows if item["outcome"] == "branch_match"),
            "mismatch": sum(1 for item in branch_rows if item["outcome"] == "branch_mismatch"),
            "note": "code-branch regression only; never a physical result",
        },
        "not_applicable": {
            "trials": len(not_applicable),
            "reason": "no completed place attempt",
        },
        "limitations": [
            "Only two linked placement trials have a post-release side observation; both are 12-06 lateral offsets.",
            "Four confirmed not-seated placements (12-01 P03/P04, 12-04, late-slot) have no side view; the validator refuses them.",
            "The 12-06 side-depth label and the operator note come from the same session and the same operator/author.",
            "The lateral gate is an experiment rule; verify_insertion reports lateral_assessed=false.",
            "The 12-05 static frames are calibration references, not attempts.",
            "No independently confirmed seated placement exists, so seated recall is not estimable.",
            "The invalid and branch sets are synthetic; real invalid observations are zero.",
        ],
    }
    write_json(out / "summary.json", summary)

    sampling = {
        "schema": "jcheng.research.tray.sampling_manifest.v2",
        "cases": [
            {
                "trial_id": item["trial_id"],
                "group": item["group"],
                "prediction": item["prediction"],
                "validator_verdict": item["validator_verdict"],
                "skill_only_prediction": item["skill_only_prediction"],
                "reference_label": item["reference_label"],
                "reference_scored": item["reference_scored"],
                "outcome": item["outcome"],
                "observation_count": item["observation_count"],
                "vertical_assessed": item["vertical_assessed"],
                "vertical_pass": item["vertical_pass"],
                "lateral_assessed": item["lateral_assessed"],
                "lateral_pass": item["lateral_pass"],
                "lateral_dy_mm": item["lateral_dy_mm"],
                "unknown_reasons": item["unknown_reasons"],
                "capture_time_utc": item["capture_time_utc"],
                "clock_domain": item["clock_domain"],
                "clock_comparable": item["clock_comparable"],
                "observation_age_ms": item["observation_age_ms"],
            }
            for item in evaluation
        ],
        "lists": {
            "scoreable_actual_placements": [item["trial_id"] for item in scoreable],
            "reference_labelled_missing_side": [item["trial_id"] for item in missing_side],
            "real_invalid_observations": [item["trial_id"] for item in real_invalid],
            "synthetic_degradation_cases": [item["trial_id"] for item in invalid_rows],
            "synthetic_branch_cases": [item["trial_id"] for item in branch_rows],
            "not_applicable": [item["trial_id"] for item in not_applicable],
        },
        "readiness": summary["sample_readiness"],
        "blind_holdout_gaps": {
            "left_offset": {"synthetic": 1, "real": 0},
            "right_offset": {"synthetic": 1, "real": 0},
            "near_threshold": {"synthetic": 2, "real": 0},
            "vertical_fail_lateral_aligned": {"synthetic": 2, "real": 0},
            "confirmed_seated_actual": {"synthetic": 0, "real": 0},
            "real_invalid": {"synthetic": 9, "real": 0},
            "note": "synthetic branch coverage is not a substitute for the pre-registered real sample",
        },
    }
    write_json(out / "sampling-manifest.json", sampling)

    perf = summary["performance"]
    print(
        "evaluator: confirmed negatives {n}, positives {p}, scoreable {s}; "
        "TN {tn}, FP {fp}, abstain {a}; skill-only FP {sfp}; "
        "FPR compose {fpr}, recall {rec}; readiness {r}".format(
            n=perf["confirmed_negative_trials"],
            p=perf["confirmed_positive_trials"],
            s=perf["scoreable_actual_trials"],
            tn=perf["true_negative"],
            fp=perf["false_positive"],
            a=perf["abstain"],
            sfp=len(skill_false_positive),
            fpr=perf["false_positive_rate_composed"]["rate"],
            rec=perf["seated_recall"]["status"],
            r=summary["sample_readiness"]["verdict"],
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
