#!/usr/bin/env python3
"""Partition-aware tray acceptance evaluator (MVE-0, round 3).

The formal blind-test sample is `blind_real` only. Regression, historical,
synthetic, development and not-applicable rows never enter the 20/20/10
readiness counts.

Metrics are computed per unique trial:
  * performance (formal): only scoreable blind_real trials with an independent
    label; false-positive denominator = confirmed not_seated, seated-recall
    denominator = confirmed seated. A zero denominator is not estimable.
  * readiness: independent-label counts for seated/not_seated plus real invalid
    observations. It is separate from the performance verdict.
  * real invalid observations: a proven real trial with missing, stale,
    unjudgeable or import-rejected observation stays in the evaluation as
    `invalid_observation` / `invalid_rejected`, with its trial ID, evidence and
    reason. It is not dropped from the invalid quota.
  * duplicates: one trial counts once. A trial appearing in both a regression
    and a blind_real partition is quarantined, not merged.

Inputs:
  --predictions  validator predictions
  --references   frozen labels (the validator never reads this file)
  --rejected     optional import-rejection records
  --plan         optional sampling-plan JSON with formal quotas and strata

Outputs: evaluation.jsonl, summary.json, sampling-manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

PHYSICAL_PARTITIONS = {"regression", "historical", "blind_real", "blind_real_pilot"}
INVALID_STATUS = {"missing", "stale", "unjudgeable", "rejected", "invalid"}
FORMAL = "blind_real"
PILOT = "blind_real_pilot"
DEFAULT_PLAN = {
    "formal_required": {"seated": 20, "not_seated": 20, "invalid": 10},
    "strata": {
        "seated": 20,
        "offset_left": 4,
        "offset_right": 4,
        "near_threshold": 4,
        "vertical_fail_lateral_aligned": 4,
        "invalid": 10,
    },
}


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


def partition_of(trial: Mapping[str, Any]) -> str:
    split = trial.get("split")
    if split == "blind_synthetic":
        return "synthetic_branch"
    if split:
        return str(split)
    group = trial.get("group")
    return {
        "linked_place": "regression",
        "missing_observation": "historical",
        "dev_calibration": "dev_calibration",
        "invalid_observation": "synthetic_invalid",
        "synthetic_branch": "synthetic_branch",
        "not_applicable": "not_applicable",
    }.get(group, "unknown")


def aggregate_trials(predictions: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    by_trial: dict[str, list[Mapping[str, Any]]] = {}
    for item in predictions:
        by_trial.setdefault(str(item["trial_id"]), []).append(item)
    trials = []
    for trial_id, items in sorted(by_trial.items()):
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
        splits = {str(item.get("split")) for item in items if item.get("split")}
        partition = partition_of(first)
        if len(splits) > 1:
            partition = "quarantined"
        trials.append(
            {
                "trial_id": trial_id,
                "group": first.get("group"),
                "split": first.get("split"),
                "partition": partition,
                "quarantine_reason": (
                    "trial_appears_in_multiple_partitions"
                    if len(splits) > 1
                    else None
                ),
                "real_trial": bool(first.get("real_trial", False)),
                "observation_status": first.get("observation_status"),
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
                "evidence_paths": first.get("evidence_paths") or [],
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


def outcome_for(trial: Mapping[str, Any], reference: Mapping[str, Any]) -> str:
    partition = trial["partition"]
    group = trial.get("group")
    label = reference.get("label")
    if group == "dev_calibration":
        return "dev_match" if trial["validator_verdict"] == label else "dev_mismatch"
    if group == "invalid_observation" or partition == "synthetic_invalid":
        return "invalid_refused" if trial["prediction"] == "unknown" else "invalid_leaked"
    if group == "synthetic_branch" or partition == "synthetic_branch":
        return "branch_match" if trial["prediction"] == label else "branch_mismatch"
    if group == "not_applicable" or partition == "not_applicable":
        return "not_applicable"
    if trial["prediction"] == "rejected":
        return "invalid_rejected"
    if trial.get("observation_status") in INVALID_STATUS:
        return "invalid_observation"
    if partition in PHYSICAL_PARTITIONS:
        return physical_outcome(trial["prediction"], label)
    return "not_scored"


def build_evaluation(
    trials: Sequence[Mapping[str, Any]],
    references: Mapping[str, Mapping[str, Any]],
    rejected: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    evaluation = []
    seen: dict[str, dict[str, Any]] = {}
    for trial in trials:
        ref = references.get(trial["trial_id"], {})
        row = {
            **trial,
            "reference_label": ref.get("label"),
            "reference_scored": bool(ref.get("scored", False)),
            "reference_independent": bool(ref.get("independent", False)),
            "reference_source": ref.get("source"),
            "reference_confidence": ref.get("confidence"),
            "stratum": ref.get("stratum") or trial.get("stratum"),
            "outcome": outcome_for(trial, ref),
        }
        evaluation.append(row)
        seen[trial["trial_id"]] = row

    rejected_by_trial: dict[str, dict[str, Any]] = {}
    for item in rejected:
        trial_id = str(item.get("trial_id") or "")
        if not trial_id:
            continue
        if trial_id in rejected_by_trial:
            existing = rejected_by_trial[trial_id]
            reasons = set(existing.get("reasons") or [])
            reasons.add(str(item.get("reason") or "import_rejected"))
            existing["reasons"] = sorted(reasons)
            continue
        rejected_by_trial[trial_id] = dict(item)
    for item in rejected_by_trial.values():
        trial_id = str(item.get("trial_id"))
        if not trial_id:
            continue
        partition = str(item.get("partition") or item.get("split") or "blind_real")
        if partition == "blind_synthetic":
            partition = "synthetic_branch"
        ref = references.get(trial_id, {})
        if trial_id in seen:
            # A rejected row and an imported row for the same trial cannot be
            # merged. Keep both visible and quarantine the trial.
            existing = seen[trial_id]
            existing["outcome"] = "quarantined_trial"
            existing["quarantine_reason"] = "trial_appears_in_import_and_rejection"
            continue
        row = {
            "trial_id": trial_id,
            "group": item.get("group", "blind_real"),
            "split": partition,
            "partition": partition,
            "real_trial": bool(item.get("real_trial", True)),
            "observation_status": "rejected",
            "execution_status": item.get("execution_status"),
            "observation_count": 1,
            "prediction": "rejected",
            "validator_verdict": None,
            "skill_only_prediction": None,
            "vertical_assessed": None,
            "vertical_pass": None,
            "lateral_assessed": None,
            "lateral_pass": None,
            "lateral_dy_mm": None,
            "lateral_tolerance_mm": None,
            "unknown_reasons": item.get("reasons") or [str(item.get("reason") or "import_rejected")],
            "capture_time_utc": item.get("capture_time_utc"),
            "capture_time_source": item.get("capture_time_source"),
            "clock_domain": item.get("clock_domain"),
            "clock_comparable": item.get("clock_comparable"),
            "observation_age_ms": item.get("age_ms"),
            "link_status": item.get("link_status"),
            "freshness": item.get("freshness"),
            "evidence_paths": item.get("evidence_paths") or [],
            "reference_label": ref.get("label"),
            "reference_scored": bool(ref.get("scored", False)),
            "reference_independent": bool(ref.get("independent", False)),
            "reference_source": ref.get("source"),
            "reference_confidence": ref.get("confidence"),
            "stratum": ref.get("stratum") or item.get("stratum"),
            "outcome": "invalid_rejected",
        }
        evaluation.append(row)
        seen[trial_id] = row

    # A trial cannot be both regression and formal blind. Quarantine, do not
    # merge.
    by_id: dict[str, list[dict[str, Any]]] = {}
    for row in evaluation:
        by_id.setdefault(row["trial_id"], []).append(row)
    for trial_id, rows in by_id.items():
        partitions = {row["partition"] for row in rows}
        if "regression" in partitions and FORMAL in partitions:
            for row in rows:
                row["outcome"] = "quarantined_trial"
                row["quarantine_reason"] = "trial_appears_in_regression_and_blind_real"
    return evaluation


def physical_metrics(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    scoreable = [
        row
        for row in rows
        if row["partition"] in PHYSICAL_PARTITIONS
        and row["outcome"] != "quarantined_trial"
        and row["reference_scored"]
        and row["reference_label"] in {"seated", "not_seated"}
        and row["observation_status"] == "valid"
        and row["prediction"] in {"seated", "not_seated"}
    ]
    negatives = [row for row in scoreable if row["reference_label"] == "not_seated"]
    positives = [row for row in scoreable if row["reference_label"] == "seated"]
    fp = [row for row in negatives if row["prediction"] == "seated"]
    tn = [row for row in negatives if row["prediction"] == "not_seated"]
    tp = [row for row in positives if row["prediction"] == "seated"]
    fn = [row for row in positives if row["prediction"] == "not_seated"]
    return {
        "scoreable": len(scoreable),
        "confirmed_negative": len(negatives),
        "confirmed_positive": len(positives),
        "true_negative": len(tn),
        "false_positive": len(fp),
        "true_positive": len(tp),
        "false_negative": len(fn),
        "false_positive_rate": rate(len(fp), len(negatives)),
        "seated_recall": rate(len(tp), len(positives)),
        "false_negative_rate": rate(len(fn), len(positives)),
        "judgeable": {
            "numerator": len(tn) + len(fp),
            "denominator": len(negatives),
            "rate": round((len(tn) + len(fp)) / len(negatives), 4) if negatives else None,
            "status": "estimated" if negatives else "not_estimable",
        },
    }


def partition_summary(rows: Sequence[Mapping[str, Any]], partition: str) -> dict[str, Any]:
    subset = [row for row in rows if row["partition"] == partition]
    if partition in PHYSICAL_PARTITIONS:
        metrics = physical_metrics(subset)
        metrics["invalid_observations"] = sum(
            1
            for row in subset
            if row["observation_status"] in INVALID_STATUS or row["prediction"] == "rejected"
        )
        metrics["unscored_unknown"] = sum(
            1 for row in subset if row["outcome"] == "abstain"
        )
        metrics["quarantined"] = sum(
            1 for row in subset if row["outcome"] == "quarantined_trial"
        )
        return metrics
    return {
        "trials": len(subset),
        "outcomes": _counts(row["outcome"] for row in subset),
    }


def _counts(values: Sequence[str]) -> dict[str, int]:
    result: dict[str, int] = {}
    for value in values:
        result[value] = result.get(value, 0) + 1
    return dict(sorted(result.items()))


def readiness_for(rows: Sequence[Mapping[str, Any]], plan: Mapping[str, Any]) -> dict[str, Any]:
    formal = [
        row
        for row in rows
        if row["partition"] == FORMAL and row["outcome"] != "quarantined_trial"
    ]
    required = plan.get("formal_required", DEFAULT_PLAN["formal_required"])
    reference_seated = sum(
        1
        for row in formal
        if row["reference_scored"] and row["reference_label"] == "seated"
    )
    reference_not_seated = sum(
        1
        for row in formal
        if row["reference_scored"] and row["reference_label"] == "not_seated"
    )
    invalid_real = sum(
        1
        for row in formal
        if row["observation_status"] in INVALID_STATUS or row["prediction"] == "rejected"
    )
    scoreable_seated = sum(
        1
        for row in formal
        if row["reference_scored"]
        and row["reference_label"] == "seated"
        and row["observation_status"] == "valid"
        and row["prediction"] in {"seated", "not_seated"}
    )
    scoreable_not_seated = sum(
        1
        for row in formal
        if row["reference_scored"]
        and row["reference_label"] == "not_seated"
        and row["observation_status"] == "valid"
        and row["prediction"] in {"seated", "not_seated"}
    )
    counts = {
        "seated": reference_seated,
        "not_seated": reference_not_seated,
        "invalid": invalid_real,
    }
    met = all(counts[key] >= int(required[key]) for key in ("seated", "not_seated", "invalid"))
    return {
        "required": dict(required),
        "reference_ready_unique_trials": counts,
        "scoreable_unique_trials": {
            "seated": scoreable_seated,
            "not_seated": scoreable_not_seated,
            "invalid": invalid_real,
        },
        "gap": {
            key: max(0, int(required[key]) - counts[key])
            for key in ("seated", "not_seated", "invalid")
        },
        "met": met,
        "verdict": "met" if met else "not_met",
        "count_basis": "unique blind_real trial_id; regression/historical/synthetic excluded",
    }


def stratum_coverage(rows: Sequence[Mapping[str, Any]], plan: Mapping[str, Any]) -> dict[str, Any]:
    formal = [
        row
        for row in rows
        if row["partition"] == FORMAL and row["outcome"] != "quarantined_trial"
    ]
    targets = plan.get("strata", DEFAULT_PLAN["strata"])
    counts: dict[str, int] = {}
    for row in formal:
        stratum = row.get("stratum") or "unclassified"
        counts[stratum] = counts.get(stratum, 0) + 1
    return {
        "counts": dict(sorted(counts.items())),
        "targets": dict(targets),
        "gap": {
            key: max(0, int(target) - counts.get(key, 0))
            for key, target in targets.items()
        },
        "uncovered": [key for key in targets if counts.get(key, 0) == 0],
    }


def score_trials(
    trials: Sequence[Mapping[str, Any]],
    references: Mapping[str, Mapping[str, Any]],
    rejected: Sequence[Mapping[str, Any]] = (),
    plan: Mapping[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    plan = plan or DEFAULT_PLAN
    evaluation = build_evaluation(trials, references, rejected)
    partitions = sorted({row["partition"] for row in evaluation})
    summary = {
        "schema": "jcheng.research.tray.evaluation_summary.v3",
        "partitions": {partition: partition_summary(evaluation, partition) for partition in partitions},
        "partition_counts": _counts(row["partition"] for row in evaluation),
        "blind_real": {
            "performance": partition_summary(evaluation, FORMAL),
            "readiness": readiness_for(evaluation, plan),
            "coverage": stratum_coverage(evaluation, plan),
            "verdict": "not_evaluable",
            "verdict_reason": "no scoreable blind_real trials" if not any(
                row["partition"] == FORMAL for row in evaluation
            ) else "formal sample incomplete; see readiness",
        },
        "blind_real_pilot": partition_summary(evaluation, PILOT),
        "regression": partition_summary(evaluation, "regression"),
        "historical": partition_summary(evaluation, "historical"),
        "synthetic": {
            "branch": partition_summary(evaluation, "synthetic_branch"),
            "invalid": partition_summary(evaluation, "synthetic_invalid"),
        },
        "dev_calibration": partition_summary(evaluation, "dev_calibration"),
        "not_applicable": partition_summary(evaluation, "not_applicable"),
        "all_trials": len(evaluation),
    }
    formal_perf = summary["blind_real"]["performance"]
    if formal_perf["scoreable"] == 0:
        summary["blind_real"]["verdict"] = "not_evaluable"
    else:
        summary["blind_real"]["verdict"] = "inconclusive"
    summary["sample_readiness"] = summary["blind_real"]["readiness"]
    summary["performance"] = formal_perf

    sampling = {
        "schema": "jcheng.research.tray.sampling_manifest.v3",
        "cases": [
            {
                "trial_id": row["trial_id"],
                "partition": row["partition"],
                "group": row["group"],
                "prediction": row["prediction"],
                "validator_verdict": row["validator_verdict"],
                "skill_only_prediction": row["skill_only_prediction"],
                "reference_label": row["reference_label"],
                "reference_scored": row["reference_scored"],
                "observation_status": row["observation_status"],
                "outcome": row["outcome"],
                "observation_count": row["observation_count"],
                "vertical_assessed": row["vertical_assessed"],
                "vertical_pass": row["vertical_pass"],
                "lateral_assessed": row["lateral_assessed"],
                "lateral_pass": row["lateral_pass"],
                "lateral_dy_mm": row["lateral_dy_mm"],
                "stratum": row.get("stratum"),
                "unknown_reasons": row["unknown_reasons"],
                "evidence_paths": row["evidence_paths"],
                "capture_time_utc": row["capture_time_utc"],
                "clock_domain": row["clock_domain"],
                "clock_comparable": row["clock_comparable"],
                "observation_age_ms": row["observation_age_ms"],
            }
            for row in evaluation
        ],
        "partitions": {
            "regression": [row["trial_id"] for row in evaluation if row["partition"] == "regression"],
            "historical": [row["trial_id"] for row in evaluation if row["partition"] == "historical"],
            "blind_real": [row["trial_id"] for row in evaluation if row["partition"] == FORMAL],
            "blind_real_pilot": [row["trial_id"] for row in evaluation if row["partition"] == PILOT],
            "synthetic_branch": [row["trial_id"] for row in evaluation if row["partition"] == "synthetic_branch"],
            "synthetic_invalid": [row["trial_id"] for row in evaluation if row["partition"] == "synthetic_invalid"],
        },
        "readiness": summary["sample_readiness"],
        "coverage": summary["blind_real"]["coverage"],
        "real_invalid_observations": [
            {
                "trial_id": row["trial_id"],
                "partition": row["partition"],
                "reason": row["unknown_reasons"],
                "evidence_paths": row["evidence_paths"],
            }
            for row in evaluation
            if row["observation_status"] in INVALID_STATUS or row["prediction"] == "rejected"
        ],
    }
    return evaluation, summary, sampling


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--references", required=True, type=Path)
    parser.add_argument("--rejected", type=Path, default=None)
    parser.add_argument("--plan", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    args = parser.parse_args(argv)

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    predictions = load_jsonl(args.predictions)
    references = json.loads(args.references.read_text(encoding="utf-8"))["references"]
    rejected = load_jsonl(args.rejected) if args.rejected and args.rejected.exists() else []
    plan = json.loads(args.plan.read_text(encoding="utf-8")) if args.plan else DEFAULT_PLAN
    trials = aggregate_trials(predictions)
    evaluation, summary, sampling = score_trials(trials, references, rejected, plan)

    summary["inputs"] = {
        "predictions_sha256": sha256_file(args.predictions),
        "references_sha256": sha256_file(args.references),
        "rejected_sha256": sha256_file(args.rejected) if args.rejected and args.rejected.exists() else None,
        "plan_sha256": sha256_file(args.plan) if args.plan and args.plan.exists() else None,
    }
    write_jsonl(out / "evaluation.jsonl", evaluation)
    write_json(out / "summary.json", summary)
    write_json(out / "sampling-manifest.json", sampling)

    formal = summary["blind_real"]["performance"]
    readiness = summary["blind_real"]["readiness"]
    print(
        "evaluator: partitions {p}; blind_real scoreable {s}, "
        "FPR {fpr}, recall {rec}; readiness {r}".format(
            p=summary["partition_counts"],
            s=formal["scoreable"],
            fpr=formal["false_positive_rate"]["rate"],
            rec=formal["seated_recall"]["status"],
            r=readiness["verdict"],
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
