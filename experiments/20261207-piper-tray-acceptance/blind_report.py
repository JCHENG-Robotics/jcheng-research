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
    report = {
        "schema": "jcheng.research.tray.blind_run.v1",
        "batch_id": imported.get("batch_id"),
        "import": {
            "raw_rows": imported.get("raw_rows"),
            "imported_unique_trials": imported.get("imported_unique_trials"),
            "duplicates_collapsed": imported.get("duplicates_collapsed"),
            "conflicts_rejected": imported.get("conflicts_rejected"),
            "splits": imported.get("splits"),
            "strata": imported.get("strata"),
        },
        "score": {
            "groups": score.get("groups"),
            "performance": score.get("performance"),
            "synthetic_branch": score.get("synthetic_branch"),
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
            "physical_performance": "inconclusive: no seated positive; only the two P03/P04 regression negatives",
            "sample_readiness": score.get("sample_readiness", {}).get("verdict"),
        },
        "gaps": imported.get("gaps", [])
        + score.get("limitations", []),
    }
    args.out.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        "blind-run: {i} imported, {b} branch matches; physical {p}; readiness {r}".format(
            i=imported.get("imported_unique_trials"),
            b=score.get("synthetic_branch", {}).get("match"),
            p=score.get("performance", {}).get("verdict"),
            r=score.get("sample_readiness", {}).get("verdict"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
