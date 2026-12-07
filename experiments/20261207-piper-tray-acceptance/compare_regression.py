#!/usr/bin/env python3
"""Compare the pre-change and post-change validator predictions per trial.

Keeps P03/P04 explicitly in the regression set: their prediction must not
change. The only expected change is the static calibration seated frame:
before it was accepted as seated from the vertical contour alone; after the
two-axis rule it is UNKNOWN because the lateral axis is unassessed. Its skill
verdict remains seated, and the development match still uses that verdict.

Inputs are JSONL prediction files; outputs one JSON diff.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


def load_predictions(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            trial = str(row["trial_id"])
            validator = row.get("validator") or {}
            result.setdefault(
                trial,
                {
                    "group": row.get("group"),
                    "prediction": row.get("prediction"),
                    "skill_only_prediction": validator.get("skill_only_prediction"),
                    "unknown_reasons": row.get("unknown_reasons") or [],
                },
            )
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--before-commit", default="1c2d7db")
    parser.add_argument("--after-label", default="working-tree")
    args = parser.parse_args(argv)

    before = load_predictions(args.before)
    after = load_predictions(args.after)
    trials = []
    unchanged = 0
    changed = 0
    for trial in sorted(set(before) | set(after)):
        old = before.get(trial)
        new = after.get(trial)
        if old is None:
            trials.append({"trial_id": trial, "status": "added", "after": new})
            continue
        if new is None:
            trials.append({"trial_id": trial, "status": "removed", "before": old})
            continue
        same = (
            old["prediction"] == new["prediction"]
            and old["skill_only_prediction"] == new["skill_only_prediction"]
        )
        if same:
            unchanged += 1
            trials.append(
                {
                    "trial_id": trial,
                    "group": old["group"],
                    "status": "unchanged",
                    "prediction": old["prediction"],
                    "skill_only_prediction": old["skill_only_prediction"],
                }
            )
        else:
            changed += 1
            trials.append(
                {
                    "trial_id": trial,
                    "group": new["group"],
                    "status": "changed",
                    "before_prediction": old["prediction"],
                    "after_prediction": new["prediction"],
                    "before_skill_only": old["skill_only_prediction"],
                    "after_skill_only": new["skill_only_prediction"],
                    "after_unknown_reasons": new["unknown_reasons"],
                }
            )
    diff = {
        "schema": "jcheng.research.tray.regression_diff.v1",
        "before_commit": args.before_commit,
        "after_label": args.after_label,
        "summary": {
            "before_trials": len(before),
            "after_trials": len(after),
            "unchanged": unchanged,
            "changed": changed,
            "added": sum(1 for item in trials if item["status"] == "added"),
            "removed": sum(1 for item in trials if item["status"] == "removed"),
        },
        "regression_holdouts": [
            item
            for item in trials
            if item["trial_id"] in {"A-20261206-P03", "A-20261206-P04"}
        ],
        "trials": trials,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(diff, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        "regression: unchanged {u}, changed {c}, added {a}, removed {r}".format(
            u=unchanged,
            c=changed,
            a=diff["summary"]["added"],
            r=diff["summary"]["removed"],
        )
    )
    for item in diff["trials"]:
        if item["status"] == "changed":
            print(
                "  changed {t}: {b} -> {a} ({r})".format(
                    t=item["trial_id"],
                    b=item["before_prediction"],
                    a=item["after_prediction"],
                    r=",".join(item["after_unknown_reasons"]),
                )
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
