#!/usr/bin/env python3
"""Combine the blind import report and the blind score summary."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-report", required=True, type=Path)
    parser.add_argument("--score-summary", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    imported = json.loads(args.import_report.read_text(encoding="utf-8"))
    score = json.loads(args.score_summary.read_text(encoding="utf-8"))
    branch = (score.get("synthetic") or {}).get("branch") or {}
    branch_outcomes = branch.get("outcomes") or {}
    blind_real = score.get("blind_real") or {}
    report = {
        "schema": "jcheng.research.tray.blind_run.v2",
        "batch_id": imported.get("batch_id"),
        "import": {
            "raw_rows": imported.get("raw_rows"),
            "imported_unique_trials": imported.get("imported_unique_trials"),
            "duplicates_collapsed": imported.get("duplicates_collapsed"),
            "conflicts_rejected": imported.get("conflicts_rejected"),
            "rejected_unique_trials": imported.get("rejected_unique_trials"),
            "real_invalid_rejected": imported.get("real_invalid_rejected"),
            "splits": imported.get("splits"),
            "strata": imported.get("strata"),
        },
        "score": {
            "partitions": score.get("partition_counts"),
            "blind_real": blind_real,
            "regression": score.get("regression"),
            "synthetic": score.get("synthetic"),
            "sample_readiness": score.get("sample_readiness"),
        },
        "holdout_coverage": {
            "left_offset": "covered synthetic; no real",
            "right_offset": "covered synthetic; no real",
            "near_threshold": "covered synthetic (2); no real",
            "vertical_fail_lateral_aligned": "covered synthetic; no real",
            "confirmed_seated_actual": "NOT COVERED",
            "blind_real": "NOT COVERED",
            "real_invalid": "NOT COVERED",
        },
        "verdict": {
            "pipeline": "passed: import, dedup, conflict rejection and scoring ran",
            "physical_performance": blind_real.get("verdict"),
            "physical_reason": blind_real.get("verdict_reason"),
            "sample_readiness": (score.get("sample_readiness") or {}).get("verdict"),
        },
        "gaps": imported.get("gaps", []),
    }
    args.out.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        "blind-run: {i} imported, {b} branch matches; physical {p}; readiness {r}".format(
            i=imported.get("imported_unique_trials"),
            b=branch_outcomes.get("branch_match"),
            p=blind_real.get("verdict"),
            r=(score.get("sample_readiness") or {}).get("verdict"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
