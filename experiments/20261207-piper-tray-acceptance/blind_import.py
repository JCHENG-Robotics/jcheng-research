#!/usr/bin/env python3
"""Import, validate and de-duplicate a blind tray batch.

The batch contains observations only; labels live in a separate file and are
written to blind-references.json. The validator never sees that file.

A rejected real trial is not dropped: blind-rejected.jsonl keeps its trial ID,
split/partition, evidence paths, label (if any) and reason, so the evaluator
can count it as an invalid observation.

Partitions:
  regression, blind_real, blind_real_pilot, blind_synthetic.
Only blind_real enters the formal 20/20/10 readiness count.

Checks:
  * frozen validator hash and calibration hashes;
  * real partitions carry real_trial=true and evidence_paths;
  * raw_paths and raw_sha256 are equal-length, each file exists and matches;
  * blind_real/pilot need an independent label, unless the observation is
    missing/stale/unjudgeable and the trial itself is proven real;
  * identical duplicate trials are collapsed; conflicting duplicates are
    rejected as a whole (never merged).
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

REQUIRED_OBSERVATION_FIELDS = ("trial_id", "split", "group", "observation_type")
REAL_SPLITS = {"blind_real", "blind_real_pilot"}
INVALID_STATUS = {"missing", "stale", "unjudgeable"}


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


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--workspace-root", required=True, type=Path)
    parser.add_argument("--validator-path", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    workspace = args.workspace_root.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    labels_doc = json.loads(args.labels.read_text(encoding="utf-8"))
    labels = labels_doc["labels"]
    rows = load_jsonl(args.batch)

    errors: list[str] = []
    expected_validator = config.get("algorithm", {}).get("validator_sha256")
    actual_validator = sha256_file(args.validator_path)
    if expected_validator and expected_validator != actual_validator:
        errors.append(
            f"validator hash mismatch: config {expected_validator}, actual {actual_validator}"
        )
    for key, relative in (
        ("seated_20261206_sha256", "servo_session/.refs/seated_20261206.json"),
        ("side_ref_sha256", "servo_session/runs_20261205/side_ref.json"),
    ):
        expected = config.get("calibration", {}).get(key)
        path = workspace / relative
        if expected and path.exists() and sha256_file(path) != expected:
            errors.append(f"calibration hash mismatch: {key}")
        if expected and not path.exists():
            errors.append(f"calibration file missing: {relative}")
    if errors:
        for item in errors:
            print(f"blind-import: {item}")
        return 1

    imported: dict[str, dict[str, Any]] = {}
    canonical_seen: dict[str, str] = {}
    rejected_trials: dict[str, dict[str, Any]] = {}
    duplicates = 0
    conflicts = 0

    def reject(row: Mapping[str, Any], reason: str) -> None:
        trial = str(row.get("trial_id", "")).strip()
        if not trial:
            return
        record = rejected_trials.setdefault(
            trial,
            {
                "trial_id": trial,
                "split": row.get("split"),
                "partition": row.get("split"),
                "group": row.get("group"),
                "real_trial": bool(row.get("real_trial", False)),
                "observation_status": row.get("observation_status"),
                "evidence_paths": row.get("evidence_paths") or [],
                "reference_label": (labels.get(trial) or {}).get("label"),
                "reference_source": (labels.get(trial) or {}).get("source"),
                "independent": bool((labels.get(trial) or {}).get("independent", False)),
                "stratum": (labels.get(trial) or {}).get("stratum") or row.get("stratum"),
                "capture_time_utc": row.get("capture_time_utc"),
                "age_ms": row.get("age_ms"),
                "clock_domain": row.get("clock_domain"),
                "clock_comparable": row.get("clock_comparable"),
                "reasons": [],
            },
        )
        record["reasons"].append(reason)

    for row in rows:
        trial = str(row.get("trial_id", "")).strip()
        missing = [field for field in REQUIRED_OBSERVATION_FIELDS if not row.get(field)]
        if missing:
            reject(row, "missing_fields:" + ",".join(missing))
            continue
        split = str(row["split"])
        if split not in {"regression", "blind_real", "blind_real_pilot", "blind_synthetic"}:
            reject(row, "unknown_split")
            continue
        if trial in rejected_trials:
            # A trial with any rejected row is quarantined as a whole.
            reject(row, "trial_already_rejected")
            continue
        label = labels.get(trial)
        real = split in REAL_SPLITS
        if real:
            if row.get("real_trial") is not True:
                reject(row, "real_trial_not_declared")
                continue
            if not (row.get("evidence_paths") or []):
                reject(row, "missing_evidence_paths")
                continue
        observation_invalid = row.get("observation_status") in INVALID_STATUS
        if label is None:
            if not (real and observation_invalid):
                reject(row, "missing_label")
                continue
        elif real and not label.get("independent"):
            reject(row, "blind_real_without_independent_label")
            continue
        payload = canonical({key: value for key, value in row.items() if key != "split"})
        if trial in canonical_seen:
            if canonical_seen[trial] == payload:
                duplicates += 1
                continue
            conflicts += 1
            imported.pop(trial, None)
            reject(row, "conflicting_duplicate")
            continue
        paths = list(row.get("raw_paths") or [])
        hashes = list(row.get("raw_sha256") or [])
        if len(paths) != len(hashes):
            reject(row, "raw_hash_count_mismatch")
            continue
        bad = None
        for relative, expected in zip(paths, hashes):
            path = workspace / relative
            if not path.exists():
                bad = "missing_raw_file"
                break
            if not expected or sha256_file(path) != expected:
                bad = "raw_hash_mismatch"
                break
        if bad:
            reject(row, bad)
            continue
        calibration = row.get("calibration_path")
        if calibration:
            expected = row.get("calibration_sha256")
            path = workspace / calibration
            if not path.exists():
                reject(row, "calibration_missing")
                continue
            if expected and sha256_file(path) != expected:
                reject(row, "calibration_mismatch")
                continue
        canonical_seen[trial] = payload
        imported[trial] = row

    # Quarantine any trial that also has a rejection record.
    for trial in list(imported):
        if trial in rejected_trials:
            imported.pop(trial, None)
    imported_labels = {trial: labels[trial] for trial in imported if trial in labels}

    with (out / "blind-observations.jsonl").open("w", encoding="utf-8") as handle:
        for trial in sorted(imported):
            handle.write(json.dumps(imported[trial], sort_keys=True) + "\n")
    (out / "blind-references.json").write_text(
        json.dumps(
            {
                "schema": "jcheng.research.tray.blind_references.v1",
                "references": imported_labels,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (out / "blind-known-trials.json").write_text(
        json.dumps(
            {
                "schema": "jcheng.research.tray.known_trials.v1",
                "trials": [
                    {"trial_id": trial, "group": imported[trial]["group"]}
                    for trial in sorted(imported)
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    with (out / "blind-rejected.jsonl").open("w", encoding="utf-8") as handle:
        for trial in sorted(rejected_trials):
            record = rejected_trials[trial]
            record["reasons"] = sorted(set(record["reasons"]))
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def split_count(name: str) -> int:
        return sum(1 for row in imported.values() if row.get("split") == name)

    strata: dict[str, int] = {}
    for row in imported.values():
        label = imported_labels.get(row["trial_id"], {})
        stratum = label.get("stratum") or row.get("stratum") or "unclassified"
        strata[stratum] = strata.get(stratum, 0) + 1

    real_rejected = [
        record
        for record in rejected_trials.values()
        if record.get("split") in REAL_SPLITS
    ]
    report = {
        "schema": "jcheng.research.tray.blind_import.v2",
        "batch_id": config.get("batch_id"),
        "config_sha256": sha256_file(args.config),
        "validator_sha256": actual_validator,
        "raw_rows": len(rows),
        "imported_unique_trials": len(imported),
        "duplicates_collapsed": duplicates,
        "conflicts_rejected": conflicts,
        "rejected_unique_trials": len(rejected_trials),
        "real_invalid_rejected": len(real_rejected),
        "rejected_trials": list(rejected_trials.values()),
        "splits": {
            "regression": split_count("regression"),
            "blind_real": split_count("blind_real"),
            "blind_real_pilot": split_count("blind_real_pilot"),
            "blind_synthetic": split_count("blind_synthetic"),
        },
        "strata": dict(sorted(strata.items())),
        "units": config.get("units"),
        "coordinate_direction": config.get("coordinate_direction"),
        "tolerances": config.get("tolerances"),
        "gaps": [
            "formal blind_real count is separate from regression and synthetic",
            "no independently confirmed seated actual placement yet"
            if not any(
                labels.get(row["trial_id"], {}).get("label") == "seated"
                for row in imported.values()
                if row.get("split") == "blind_real"
            )
            else "seated sample present",
            "real invalid observations are listed in blind-rejected.jsonl"
            if real_rejected
            else "no real invalid observation in this batch",
        ],
    }
    (out / "blind-import-report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        "blind-import: {i} imported, {d} duplicates, {c} conflicts, {r} rejected, {rr} real rejected".format(
            i=len(imported),
            d=duplicates,
            c=conflicts,
            r=len(rejected_trials),
            rr=len(real_rejected),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
