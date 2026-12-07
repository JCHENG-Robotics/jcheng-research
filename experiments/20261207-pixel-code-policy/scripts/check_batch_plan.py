#!/usr/bin/env python3
"""Check the frozen batch-1 collection and review plan, v2 (read-only).

v2 fixes the pre-capture plan:

- feasibility targets are dev/val only; holdout is not used in batch 1;
- negative subtypes are slip and empty_close/other; "closed but not lifted"
  is an observability sample, not a negative by itself;
- the primary decision is lift+1.0 s; a later slip and place outcome are
  recorded separately;
- camera-bus sync is frozen to the v2 statistics and tolerance.

Usage:

    python3 -I scripts/check_batch_plan.py --plan data/batch1_plan.v2.json \
        --out data/batch1_plan_check.v2.json

    python3 -I scripts/check_batch_plan.py --self-test
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SCHEMA = "jcheng.pcp_retention_batch_plan.v2"
TARGET_LABELS = ("held", "slipped", "lost-or-empty")
NEGATIVE_KINDS = ("slip", "empty_close", "other")
REJECTION_CODES = ("occlusion", "stale", "out_of_order", "wrong_target", "dropped_frames")
SPLITS = ("dev", "val")
SYNC_MIN_SAMPLES = 30
SYNC_P95_MAX_MS = 33.3
SYNC_MAX_MAX_MS = 50.0


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def check_plan(data: Any) -> dict:
    reasons: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return {"passed": False, "reasons": ["plan_not_object"], "warnings": []}
    if data.get("schema") != SCHEMA:
        reasons.append("schema_invalid")
    for key in ("batch_id", "frozen_at", "policy_id"):
        if not isinstance(data.get(key), str) or not data[key]:
            reasons.append(f"{key}_missing")
    authorization = data.get("authorization")
    if not isinstance(authorization, str) or "offline" not in authorization.lower():
        reasons.append("authorization_not_offline")

    window = data.get("retention_window")
    if not isinstance(window, dict):
        reasons.append("retention_window_missing")
    else:
        if not _is_number(window.get("lead_s")) or window["lead_s"] < 0.5:
            reasons.append("retention_lead_lt_0_5")
        if window.get("primary_decision") != "lift_s + 1.0":
            reasons.append("primary_decision_not_lift_plus_1")
        for key in ("post_decision", "no_lift_rule", "duplicate_rule"):
            if not isinstance(window.get(key), str) or not window[key]:
                reasons.append(f"retention_{key}_missing")

    sync = data.get("camera_bus_sync")
    if not isinstance(sync, dict):
        reasons.append("camera_bus_sync_missing")
    else:
        if sync.get("policy_id") != data.get("policy_id"):
            reasons.append("camera_bus_sync_policy_mismatch")
        if not isinstance(sync.get("statistic"), str) or not sync["statistic"]:
            reasons.append("camera_bus_sync_statistic_missing")
        samples = sync.get("min_samples")
        if not isinstance(samples, int) or samples < SYNC_MIN_SAMPLES:
            reasons.append("camera_bus_sync_min_samples_lt_30")
        p95 = sync.get("p95_abs_max_ms")
        if not _is_number(p95) or p95 > SYNC_P95_MAX_MS + 1e-9:
            reasons.append("camera_bus_sync_p95_too_loose")
        maximum = sync.get("max_abs_max_ms")
        if not _is_number(maximum) or maximum > SYNC_MAX_MAX_MS + 1e-9:
            reasons.append("camera_bus_sync_max_too_loose")
        if not isinstance(sync.get("denominator_rule"), str) or not sync["denominator_rule"]:
            reasons.append("camera_bus_sync_denominator_rule_missing")

    sessions_raw = data.get("sessions")
    sessions: dict[str, dict] = {}
    if not isinstance(sessions_raw, dict) or not sessions_raw:
        reasons.append("sessions_missing")
    else:
        for name, session in sessions_raw.items():
            if not isinstance(session, dict):
                reasons.append(f"session_not_object:{name}")
                continue
            if session.get("split") not in SPLITS:
                reasons.append(f"session_split_not_dev_val:{name}")
            if not isinstance(session.get("calibration_policy"), str) or not session["calibration_policy"]:
                reasons.append(f"session_calibration_policy_missing:{name}")
            sessions[name] = session
        if any(session.get("split") == "holdout" for session in sessions.values()):
            reasons.append("holdout_in_batch1")

    slots = data.get("slots")
    if not isinstance(slots, list) or not slots:
        reasons.append("slots_missing")
        slots = []

    ids: Counter = Counter()
    labels: Counter = Counter()
    kinds: Counter = Counter()
    objects: set[str] = set()
    reviewers: set[str] = set()
    second_review = 0
    for index, slot in enumerate(slots):
        if not isinstance(slot, dict):
            reasons.append(f"slot_not_object:{index}")
            continue
        slot_id = slot.get("slot_id")
        if not isinstance(slot_id, str) or not slot_id:
            reasons.append(f"slot_id_missing:{index}")
        else:
            ids[slot_id] += 1
        session_id = slot.get("session_id")
        if not isinstance(session_id, str) or session_id not in sessions:
            reasons.append(f"slot_session_unknown:{slot_id}")
        object_id = slot.get("object_id")
        if not isinstance(object_id, str) or not object_id:
            reasons.append(f"slot_object_missing:{slot_id}")
        else:
            objects.add(object_id)
        if not _is_number(slot.get("object_width_mm")) or slot["object_width_mm"] <= 0:
            reasons.append(f"slot_object_width_invalid:{slot_id}")
        target = slot.get("target_label")
        if target not in TARGET_LABELS:
            reasons.append(f"slot_target_invalid:{slot_id}")
        else:
            labels[target] += 1
            if target == "held":
                if slot.get("negative_kind") is not None:
                    reasons.append(f"slot_negative_kind_unexpected:{slot_id}")
            else:
                kinds[slot.get("negative_kind")] += 1
                if slot.get("negative_kind") not in NEGATIVE_KINDS:
                    reasons.append(f"slot_negative_kind_invalid:{slot_id}")
                if target == "slipped" and slot.get("negative_kind") != "slip":
                    reasons.append(f"slot_slip_kind_mismatch:{slot_id}")
                if target == "lost-or-empty" and slot.get("negative_kind") == "slip":
                    reasons.append(f"slot_lost_kind_mismatch:{slot_id}")
        reviewer = slot.get("reviewer")
        if not isinstance(reviewer, str) or not reviewer:
            reasons.append(f"slot_reviewer_missing:{slot_id}")
        else:
            reviewers.add(reviewer)
        if slot.get("second_review") is True:
            second_review += 1
            second_reviewer = slot.get("second_reviewer")
            if not isinstance(second_reviewer, str) or not second_reviewer:
                reasons.append(f"slot_second_reviewer_missing:{slot_id}")
            elif second_reviewer == reviewer:
                reasons.append(f"slot_second_reviewer_same:{slot_id}")
            else:
                reviewers.add(second_reviewer)

    for slot_id, count in ids.items():
        if count > 1:
            reasons.append(f"duplicate_slot_id:{slot_id}")

    rejection_samples = data.get("rejection_samples")
    rejection_codes: set[str] = set()
    if not isinstance(rejection_samples, list) or len(rejection_samples) < len(REJECTION_CODES):
        reasons.append("rejection_samples_missing")
    else:
        for sample in rejection_samples:
            if not isinstance(sample, dict):
                reasons.append("rejection_sample_not_object")
                continue
            code = sample.get("code")
            if code not in REJECTION_CODES:
                reasons.append(f"rejection_sample_code_invalid:{code}")
            else:
                rejection_codes.add(code)
        if rejection_codes != set(REJECTION_CODES):
            reasons.append("rejection_sample_coverage_incomplete")

    observability = data.get("observability_samples")
    observability_ids: Counter = Counter()
    if not isinstance(observability, list) or not observability:
        reasons.append("observability_samples_missing")
        observability = []
    for index, sample in enumerate(observability):
        if not isinstance(sample, dict):
            reasons.append(f"observability_sample_not_object:{index}")
            continue
        sample_id = sample.get("sample_id")
        if not isinstance(sample_id, str) or not sample_id:
            reasons.append(f"observability_sample_id_missing:{index}")
        else:
            observability_ids[sample_id] += 1
        if not isinstance(sample.get("session_id"), str) or sample["session_id"] not in sessions:
            reasons.append(f"observability_session_unknown:{sample_id}")
        if not isinstance(sample.get("object_id"), str) or not sample["object_id"]:
            reasons.append(f"observability_object_missing:{sample_id}")
        if not isinstance(sample.get("planned_observation"), str) or not sample["planned_observation"]:
            reasons.append(f"observability_note_missing:{sample_id}")
        if sample.get("counted_as_negative") is not False:
            reasons.append(f"observability_counted_as_negative:{sample_id}")
    for sample_id, count in observability_ids.items():
        if count > 1:
            reasons.append(f"duplicate_observability_id:{sample_id}")

    negatives = labels["slipped"] + labels["lost-or-empty"]
    if labels["held"] != 10:
        reasons.append(f"held_not_10:{labels['held']}")
    if negatives != 10:
        reasons.append(f"negatives_not_10:{negatives}")
    if kinds["slip"] < 4:
        reasons.append(f"slip_lt_4:{kinds['slip']}")
    if kinds["empty_close"] < 4:
        reasons.append(f"empty_close_lt_4:{kinds['empty_close']}")
    if len(sessions) < 2:
        reasons.append("sessions_lt_2")
    if len(objects) < 2:
        reasons.append("objects_lt_2")
    if len(reviewers) < 2:
        warnings.append("single_reviewer")
    required_second = math.ceil(0.2 * len(slots))
    if second_review < required_second:
        reasons.append(f"second_review_lt_{required_second}:{second_review}")

    return {
        "schema": "jcheng.pcp_retention_batch_plan_check.v2",
        "plan_schema": data.get("schema"),
        "batch_id": data.get("batch_id"),
        "passed": not reasons,
        "reasons": sorted(set(reasons)),
        "warnings": warnings,
        "counts": {
            "slots": len(slots),
            "held": labels["held"],
            "negatives": negatives,
            "negative_subtypes": dict(sorted(kinds.items())),
            "sessions": len(sessions),
            "objects": len(objects),
            "reviewers": len(reviewers),
            "second_review": second_review,
            "second_review_required": required_second,
            "rejection_samples": len(rejection_codes),
            "observability_samples": len(observability),
        },
    }


def run_self_test() -> dict:
    def slot(index: int, label: str, kind: str | None, **over: Any) -> dict:
        base = {
            "slot_id": f"S{index:02d}",
            "session_id": "S-dev" if index % 2 else "S-val",
            "object_id": "tray-128x86" if index % 2 else "box-86x128",
            "object_width_mm": 86.0,
            "target_label": label,
            "negative_kind": kind,
            "reviewer": "L1",
            "second_review": True,
            "second_reviewer": "L2",
        }
        base.update(over)
        return base

    slots = [slot(index, "held", None) for index in range(10)]
    slots += [slot(10 + index, "slipped", "slip") for index in range(4)]
    slots += [slot(14 + index, "lost-or-empty", "empty_close") for index in range(6)]
    plan = {
        "schema": SCHEMA,
        "batch_id": "selftest-v2",
        "frozen_at": "2026-12-07T00:00:00Z",
        "policy_id": "pcp-acceptance-20261207-v2",
        "authorization": "offline preparation only",
        "retention_window": {
            "lead_s": 0.5,
            "primary_decision": "lift_s + 1.0",
            "post_decision": "post-decision slip and place are separate",
            "no_lift_rule": "closed but not lifted is observability, not a negative",
            "duplicate_rule": "same video and overlapping window count once",
        },
        "camera_bus_sync": {
            "policy_id": "pcp-acceptance-20261207-v2",
            "statistic": "samples, median, p95, max",
            "min_samples": 30,
            "p95_abs_max_ms": 33.3,
            "max_abs_max_ms": 50.0,
            "denominator_rule": "missing/out-of-tolerance excluded",
        },
        "sessions": {
            "S-dev": {"split": "dev", "calibration_policy": "assign-at-capture"},
            "S-val": {"split": "val", "calibration_policy": "assign-at-capture"},
        },
        "slots": slots,
        "rejection_samples": [
            {"sample_id": f"R-{code}", "code": code} for code in REJECTION_CODES
        ],
        "observability_samples": [
            {
                "sample_id": "O01",
                "session_id": "S-dev",
                "object_id": "tray-128x86",
                "planned_observation": "closed but not lifted; label by observable state",
                "counted_as_negative": False,
            }
        ],
    }
    good = check_plan(plan)
    assert good["passed"], good
    assert good["counts"]["held"] == 10 and good["counts"]["negatives"] == 10
    assert good["counts"]["observability_samples"] == 1

    short = json.loads(json.dumps(plan))
    short["slots"] = short["slots"][:19]
    assert not check_plan(short)["passed"]

    duplicate = json.loads(json.dumps(plan))
    duplicate["slots"][1]["slot_id"] = duplicate["slots"][0]["slot_id"]
    assert any(reason.startswith("duplicate_slot_id") for reason in check_plan(duplicate)["reasons"])

    holdout = json.loads(json.dumps(plan))
    holdout["sessions"]["S-dev"]["split"] = "holdout"
    assert not check_plan(holdout)["passed"]

    review = json.loads(json.dumps(plan))
    for item in review["slots"][3:]:
        item["second_review"] = False
    assert any(reason.startswith("second_review_lt_4") for reason in check_plan(review)["reasons"])

    loose = json.loads(json.dumps(plan))
    loose["camera_bus_sync"]["p95_abs_max_ms"] = 100.0
    assert not check_plan(loose)["passed"]

    no_observability = json.loads(json.dumps(plan))
    no_observability["observability_samples"] = []
    assert not check_plan(no_observability)["passed"]

    return {
        "synthetic": True,
        "passed": True,
        "cases": [
            "valid 10+10 plan passes with observability samples",
            "19 slots fails",
            "duplicate slot id fails",
            "holdout split in batch1 fails",
            "second review below 20% fails",
            "sync p95 100 ms fails",
            "missing observability samples fails",
        ],
        "valid_plan": good,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    if args.self_test:
        report = run_self_test()
    elif args.plan is not None:
        try:
            data = json.loads(args.plan.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print(f"cannot read plan: {error}", file=sys.stderr)
            return 2
        report = check_plan(data)
    else:
        parser.error("--plan or --self-test is required")

    text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    if args.self_test:
        print(
            "self-test OK: cases={cases} valid_counts={counts}".format(
                cases=len(report["cases"]),
                counts=report["valid_plan"]["counts"],
            )
        )
        return 0
    print(f"passed={report['passed']} counts={report.get('counts')} reasons={report.get('reasons')}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
