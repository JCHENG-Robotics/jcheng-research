#!/usr/bin/env python3
"""MVE-0 evaluator for the PiPER X tray station.

Reads the frozen validator predictions (data/predictions.jsonl) and the
separately frozen reference labels (data/references.json). It never reads the
observation manifest beyond the prediction fields; the validator never reads
the references. This is the two-path split.

Scoring:
  linked_place:              prediction vs reference; true/false positive/negative
  missing_observation:      unknown is an abstention, not a detection
  dev_calibration:          development match only, not a physical denominator
  invalid_observation:      expected unknown; a refusal pass/fail
  not_applicable:           not scored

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


def outcome(group: str, prediction: str, reference: str | None, scored: bool) -> str:
    if group == "not_applicable":
        return "not_applicable"
    if group == "dev_calibration":
        return "dev_match" if prediction == reference else "dev_mismatch"
    if group == "invalid_observation":
        return "invalid_refused" if prediction == "unknown" else "invalid_leaked"
    if not scored:
        return "not_scored"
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
    predictions = load_jsonl(args.predictions)
    refs = json.loads(args.references.read_text(encoding="utf-8"))["references"]

    evaluation = []
    for item in predictions:
        trial = item["trial_id"]
        ref = refs.get(trial, {})
        label = ref.get("label")
        scored = bool(ref.get("scored", False))
        group = item["group"]
        validator = item.get("validator") or {}
        validator_verdict = (validator.get("skill") or {}).get("verdict")
        if group == "dev_calibration":
            primary = (
                "dev_match" if validator_verdict == label else "dev_mismatch"
            )
        else:
            primary = outcome(group, item["prediction"], label, scored)
        skill_only = validator.get("skill_only_prediction")
        skill_outcome = (
            outcome("linked_place", skill_only, label, scored)
            if group == "linked_place" and skill_only
            else None
        )
        evaluation.append(
            {
                "trial_id": trial,
                "group": group,
                "execution_status": item.get("execution_status"),
                "prediction": item["prediction"],
                "validator_verdict": validator_verdict,
                "skill_only_prediction": skill_only,
                "reference_label": label,
                "reference_scored": scored,
                "outcome": primary,
                "skill_only_outcome": skill_outcome,
                "unknown_reasons": item.get("unknown_reasons") or [],
                "evidence_quality": {
                    "capture_time_utc": item.get("capture_time_utc"),
                    "capture_time_source": item.get("capture_time_source"),
                    "link_status": item.get("link_status"),
                    "freshness": item.get("freshness"),
                    "lateral_dy_mm": (item.get("validator") or {}).get("lateral_dy_mm"),
                    "lateral_ok": (item.get("validator") or {}).get("lateral_ok"),
                },
            }
        )

    write_jsonl(out / "evaluation.jsonl", evaluation)

    def counts(group: str) -> dict[str, int]:
        result: dict[str, int] = {}
        for item in evaluation:
            if item["group"] == group:
                result[item["outcome"]] = result.get(item["outcome"], 0) + 1
        return dict(sorted(result.items()))

    linked = counts("linked_place")
    missing = counts("missing_observation")
    dev = counts("dev_calibration")
    invalid = counts("invalid_observation")
    linked_rows = [item for item in evaluation if item["group"] == "linked_place"]
    missing_rows = [item for item in evaluation if item["group"] == "missing_observation"]
    invalid_rows = [item for item in evaluation if item["group"] == "invalid_observation"]
    invalid_cases: dict[str, list[dict[str, Any]]] = {}
    for item in invalid_rows:
        invalid_cases.setdefault(item["trial_id"], []).append(item)
    invalid_pass = sum(
        1
        for items in invalid_cases.values()
        if all(item["prediction"] == "unknown" for item in items)
    )

    confirmed_not_seated = sum(
        1
        for item in evaluation
        if item["reference_label"] == "not_seated" and item["reference_scored"]
    )
    confirmed_seated = sum(
        1
        for item in evaluation
        if item["reference_label"] == "seated" and item["reference_scored"]
    )
    linked_side_observed = sum(
        1
        for item in linked_rows
        if item["reference_label"] == "not_seated" and item["reference_scored"]
    )
    missing_side_scored = sum(
        1
        for item in missing_rows
        if item["reference_label"] == "not_seated" and item["reference_scored"]
    )

    summary = {
        "schema": "jcheng.research.tray.evaluation_summary.v1",
        "inputs": {
            "predictions_sha256": sha256_file(args.predictions),
            "references_sha256": sha256_file(args.references),
        },
        "groups": {
            "linked_place": len(linked_rows),
            "missing_observation": len(missing_rows),
            "dev_calibration": len([item for item in evaluation if item["group"] == "dev_calibration"]),
            "invalid_observation_rows": len(invalid_rows),
            "invalid_observation_cases": len(invalid_cases),
            "not_applicable": len([item for item in evaluation if item["group"] == "not_applicable"]),
        },
        "linked_place": {
            "outcomes": linked,
            "true_negative": linked.get("true_negative", 0),
            "false_positive": linked.get("false_positive", 0),
            "true_positive": linked.get("true_positive", 0),
            "false_negative": linked.get("false_negative", 0),
            "abstain": linked.get("abstain", 0),
        },
        "linked_place_skill_only": {
            "false_positive": sum(
                1 for item in linked_rows if item["skill_only_outcome"] == "false_positive"
            ),
            "true_negative": sum(
                1 for item in linked_rows if item["skill_only_outcome"] == "true_negative"
            ),
            "note": "verify_insertion depth mode alone: both lateral 6-7 mm offsets are called seated",
        },
        "missing_observation": {
            "outcomes": missing,
            "abstain": missing.get("abstain", 0),
            "false_positive": missing.get("false_positive", 0),
            "note": "unknown is the intended refusal when no side observation exists; it is not a detection",
        },
        "dev_calibration": {
            "outcomes": dev,
            "match": dev.get("dev_match", 0),
            "mismatch": dev.get("dev_mismatch", 0),
            "note": "four static frames, development/calibration only; not attempts",
        },
        "invalid_observation": {
            "cases": len(invalid_cases),
            "refused": invalid_pass,
            "leaked": len(invalid_cases) - invalid_pass,
        },
        "denominators": {
            "confirmed_seated": confirmed_seated,
            "confirmed_not_seated": confirmed_not_seated,
            "linked_side_observed": linked_side_observed,
            "missing_side_observation": missing_side_scored,
            "no_post_observation": sum(
                1
                for item in missing_rows
                if item["reference_label"] == "unknown" and not item["reference_scored"]
            ),
            "invalid_physical": 0,
            "synthetic_invalid_cases": len(invalid_cases),
        },
        "false_positive_rate": {
            "composed": {
                "numerator": linked.get("false_positive", 0),
                "denominator": len(linked_rows),
                "rate": 0.0 if linked_rows else None,
            },
            "skill_only": {
                "numerator": sum(
                    1 for item in linked_rows if item["skill_only_outcome"] == "false_positive"
                ),
                "denominator": len(linked_rows),
                "rate": 1.0 if linked_rows else None,
            },
        },
        "seated_recall": {
            "numerator": linked.get("true_positive", 0),
            "denominator": confirmed_seated,
            "rate": None,
            "status": "not_estimable",
            "reason": "no independently confirmed seated placement trial exists in the archive",
        },
        "formal_target": {
            "required": {"seated": 20, "not_seated": 20, "invalid": 10},
            "available": {
                "seated": confirmed_seated,
                "not_seated": confirmed_not_seated,
                "invalid_physical": 0,
                "synthetic_invalid": len(invalid_cases),
            },
            "met": False,
            "verdict": "inconclusive",
        },
        "limitations": [
            "Only two linked placement trials have a post-release side observation; both are 12-06 lateral offsets.",
            "Four confirmed not-seated placements (12-01 P03/P04, 12-04, late-slot) have no side view; the validator refuses them.",
            "The 12-06 side-depth label and the operator note come from the same calibration session and the same operator/author.",
            "The lateral gate is an experiment rule, not a product skill output; verify_insertion reports lateral_assessed=false.",
            "The 12-05 static frames are calibration references, not attempts; the seated frame is the reference itself.",
            "No independently confirmed seated placement exists, so seated recall is not estimable.",
            "The invalid set is synthetic metadata degradation, not ten physical invalid observations.",
        ],
    }
    write_json(out / "summary.json", summary)

    sampling = {
        "schema": "jcheng.research.tray.sampling_manifest.v1",
        "cases": [
            {
                "trial_id": item["trial_id"],
                "group": item["group"],
                "prediction": item["prediction"],
                "validator_verdict": item["validator_verdict"],
                "reference_label": item["reference_label"],
                "outcome": item["outcome"],
                "unknown_reasons": item["unknown_reasons"],
                "capture_time_utc": item["evidence_quality"]["capture_time_utc"],
                "capture_time_source": item["evidence_quality"]["capture_time_source"],
                "lateral_dy_mm": item["evidence_quality"]["lateral_dy_mm"],
            }
            for item in evaluation
        ],
        "available": {
            "seated": confirmed_seated,
            "not_seated": confirmed_not_seated,
            "linked_side_observed_not_seated": linked_side_observed,
            "missing_side_not_seated": missing_side_scored,
            "invalid_physical": 0,
            "synthetic_invalid": len(invalid_cases),
        },
        "needed_for_formal_evaluation": {
            "seated": 20,
            "not_seated": 20,
            "invalid": 10,
        },
        "gaps": [
            "20 independently confirmed seated placements: 0 available.",
            "14 more confirmed not-seated placements with a side observation: 6 confirmed, only 2 with a side view.",
            "10 pre-registered physical invalid observations: 0; the 5 invalid cases are synthetic metadata tests.",
            "One second independent label per case (second view, second sensor, or blinded operator) is absent.",
            "The 12-01/12-04/late-slot failures need a side-view post or a re-shot observation before they can train or test the validator.",
        ],
    }
    write_json(out / "sampling-manifest.json", sampling)

    print(
        "evaluator: linked {l} (TN {tn}, FP {fp}); skill-only FP {sfp}; "
        "missing abstain {ma}; dev {dm}/{dt}; invalid {ip}/{ic}; seated recall {sr}".format(
            l=len(linked_rows),
            tn=linked.get("true_negative", 0),
            fp=linked.get("false_positive", 0),
            sfp=sum(1 for item in linked_rows if item["skill_only_outcome"] == "false_positive"),
            ma=missing.get("abstain", 0),
            dm=dev.get("dev_match", 0),
            dt=len([item for item in evaluation if item["group"] == "dev_calibration"]),
            ip=invalid_pass,
            ic=len(invalid_cases),
            sr="not_estimable",
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
