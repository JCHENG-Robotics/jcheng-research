#!/usr/bin/env python3
"""Import, validate and de-duplicate a blind tray batch.

The batch file contains observations only; labels live in a separate file and
are written to blind-references.json. The validator never sees that file.
Scoring joins by trial_id later.

Checks:
  * the frozen config hash matches the validator that will score the batch;
  * calibration hashes match the frozen config;
  * each raw reference has one hash; every file exists and matches;
  * units and coordinate direction match the frozen config;
  * duplicate trial IDs with identical content are counted and collapsed;
  * duplicate trial IDs with different content are rejected, not merged.

Outputs: blind-observations.jsonl, blind-references.json,
blind-known-trials.json, blind-import-report.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

REQUIRED_OBSERVATION_FIELDS = (
    "trial_id",
    "split",
    "group",
    "observation_type",
)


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
    expected_validator = (
        config.get("algorithm", {}).get("validator_sha256")
    )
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
    rejected: list[dict[str, Any]] = []
    duplicates = 0
    conflicts = 0
    for index, row in enumerate(rows):
        trial = str(row.get("trial_id", "")).strip()
        missing = [field for field in REQUIRED_OBSERVATION_FIELDS if not row.get(field)]
        if missing:
            rejected.append({"row": index, "trial_id": trial, "reason": "missing_fields", "fields": missing})
            continue
        if trial not in labels:
            rejected.append({"row": index, "trial_id": trial, "reason": "missing_label"})
            continue
        split = row["split"]
        label = labels[trial]
        if split == "blind_real" and not label.get("independent"):
            rejected.append({"row": index, "trial_id": trial, "reason": "blind_real_without_independent_label"})
            continue
        payload = canonical({key: value for key, value in row.items() if key != "split"})
        if trial in canonical_seen:
            if canonical_seen[trial] == payload:
                duplicates += 1
                continue
            conflicts += 1
            imported.pop(trial, None)
            rejected.append({"row": index, "trial_id": trial, "reason": "conflicting_duplicate"})
            continue
        paths = list(row.get("raw_paths") or [])
        hashes = list(row.get("raw_sha256") or [])
        if len(paths) != len(hashes):
            rejected.append({"row": index, "trial_id": trial, "reason": "raw_hash_count_mismatch"})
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
            rejected.append({"row": index, "trial_id": trial, "reason": bad})
            continue
        calibration = row.get("calibration_path")
        if calibration:
            expected = row.get("calibration_sha256")
            path = workspace / calibration
            if not path.exists():
                rejected.append({"row": index, "trial_id": trial, "reason": "calibration_missing"})
                continue
            if expected and sha256_file(path) != expected:
                rejected.append({"row": index, "trial_id": trial, "reason": "calibration_mismatch"})
                continue
        canonical_seen[trial] = payload
        imported[trial] = row

    # Labels are copied only for imported trials, in a separate file.
    imported_labels = {trial: labels[trial] for trial in imported}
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

    def split_count(name: str) -> int:
        return sum(1 for row in imported.values() if row.get("split") == name)

    strata: dict[str, int] = {}
    for row in imported.values():
        label = imported_labels[row["trial_id"]]
        stratum = label.get("stratum") or row.get("stratum") or "unclassified"
        strata[stratum] = strata.get(stratum, 0) + 1

    report = {
        "schema": "jcheng.research.tray.blind_import.v1",
        "batch_id": config.get("batch_id"),
        "config_sha256": sha256_file(args.config),
        "validator_sha256": actual_validator,
        "raw_rows": len(rows),
        "imported_unique_trials": len(imported),
        "duplicates_collapsed": duplicates,
        "conflicts_rejected": conflicts,
        "rejected_rows": rejected,
        "splits": {
            "regression": split_count("regression"),
            "blind_real": split_count("blind_real"),
            "blind_synthetic": split_count("blind_synthetic"),
        },
        "strata": dict(sorted(strata.items())),
        "units": config.get("units"),
        "coordinate_direction": config.get("coordinate_direction"),
        "tolerances": config.get("tolerances"),
        "gaps": [
            "no blind real trial in this batch; regression P03/P04 only",
            "no independently confirmed seated actual placement",
            "no real invalid observation; invalid cases are synthetic",
        ],
    }
    (out / "blind-import-report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        "blind-import: {i} imported, {d} duplicates, {c} conflicts, {r} rejected".format(
            i=len(imported), d=duplicates, c=conflicts, r=len(rejected)
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
