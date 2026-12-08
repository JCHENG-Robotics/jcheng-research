#!/usr/bin/env python3
"""Deterministic A/B/C replay for the MVE-1 tray-stage evidence experiment.

Reads the frozen JSONL manifests and prints per-episode verdicts plus the
episode-level metrics. Standard library only. No device, DDS, gateway, camera
or motion path.

The B rule is a verbatim copy of the `verification.verify_insertion` v0.2.0
depth and side-contour branches (`jcheng-skills/src/jcheng_skills/traditional.py`,
pinned by SHA-256 in `data/sources.json`). The C rule is pre-registered in
`design.md`; it adds the short-window, timestamp, object–target consistency and
invalidation checks. C never sees the ground-truth label.

Usage:
    python3 replay.py --episodes data/episodes.jsonl \
        --constructed data/constructed.jsonl \
        --json data/replay_results.json --markdown data/replay_summary.md
    python3 replay.py --self-test
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

SUCCESS = "success"
FAILURE = "failure"
UNKNOWN = "unknown"

LABELS = {SUCCESS, FAILURE, UNKNOWN}
MAX_WINDOW_MS = 2000
MAX_BOTTOM_RANGE_MM = 1.0
MAX_BOTTOM_SIGMA_MM = 1.0
MAX_LATERAL_MM = 3.0
WIDTH_MIN_MM = 100.0
WIDTH_MAX_MM = 140.0


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records = []
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{number}: {exc}") from exc
    return records


def _depth_rule(measurement: dict[str, Any]) -> tuple[str, str]:
    """The `verify_insertion` v0.2.0 depth branch, copied from the provider."""

    measured = float(measurement["measured_depth_m"])
    expected = float(measurement["expected_depth_m"])
    tolerance = float(measurement["tolerance_m"])
    error = abs(measured - expected)
    if error <= tolerance:
        return SUCCESS, "depth_within_tolerance"
    if measured <= tolerance:
        return FAILURE, "depth_empty"
    if measured < expected - tolerance:
        return FAILURE, "depth_partial_insertion"
    return UNKNOWN, "depth_over_insertion_unclassified"


def _side_contour_rule(measurement: dict[str, Any]) -> tuple[str, str]:
    """The `verify_insertion` v0.2.0 side-contour branch."""

    drop = float(measurement["contour_drop_px"])
    seated_min = float(measurement["seated_min_drop_px"])
    empty_max = float(measurement["empty_max_drop_px"])
    if seated_min <= empty_max:
        return UNKNOWN, "side_contour_invalid_bounds"
    if drop >= seated_min:
        return SUCCESS, "side_contour_seated"
    if drop <= empty_max:
        return FAILURE, "side_contour_empty"
    return FAILURE, "side_contour_rim_blocked"


def classify_a(episode: dict[str, Any]) -> tuple[str, str]:
    """A: command completion is success."""

    if episode["command_outcome"] == "COMPLETED":
        return SUCCESS, "command_completed"
    return UNKNOWN, "command_not_completed"


def classify_b(episode: dict[str, Any]) -> tuple[str, str]:
    """B: the existing single-measurement geometric postcondition."""

    measurement = episode.get("b_measurement")
    if not measurement:
        return UNKNOWN, "no_post_release_measurement"
    kind = measurement.get("kind")
    if kind == "depth":
        return _depth_rule(measurement)
    if kind == "side_contour":
        return _side_contour_rule(measurement)
    return UNKNOWN, "unsupported_measurement_kind"


def _timestamp_ok(measurement: dict[str, Any]) -> tuple[bool, str]:
    if measurement.get("timestamp_class") not in ("captured", "derived"):
        return False, "timestamp_invalid"
    if not measurement.get("after_release"):
        return False, "not_after_release"
    return True, ""


def _object_target_ok(measurement: dict[str, Any], kind: str) -> tuple[bool, str]:
    if not measurement.get("object_present", False):
        return False, "object_missing"
    if not measurement.get("target_visible", False):
        return False, "target_not_visible"
    width = measurement.get("width_mm")
    if width is not None and not (WIDTH_MIN_MM <= float(width) <= WIDTH_MAX_MM):
        return False, "width_out_of_range"
    if measurement.get("scene_shift", False):
        return False, "scene_shift"
    if measurement.get("mask_fragmented", False):
        return False, "mask_fragmented"
    if kind == "depth":
        lateral = measurement.get("dy_mm")
        if lateral is not None and abs(float(lateral)) > MAX_LATERAL_MM:
            return False, "lateral_offset"
    return True, ""


def _window_ok(measurement: dict[str, Any], kind: str) -> tuple[bool, str]:
    frames = int(measurement.get("frames", 0))
    if frames < 2:
        return False, "window_needs_two_frames"
    span = measurement.get("window_span_ms")
    if span is None or int(span) > MAX_WINDOW_MS:
        return False, "window_span_too_long"
    if kind == "depth":
        bottom_values = measurement.get("bottom_values_mm") or []
        if bottom_values:
            expected = float(measurement["expected_depth_m"]) * 1000.0
            tolerance = float(measurement["tolerance_m"]) * 1000.0
            last = float(bottom_values[-1])
            span_mm = max(bottom_values) - min(bottom_values)
            if span_mm > MAX_BOTTOM_RANGE_MM:
                if last > expected + tolerance:
                    return False, "rebound"
                return False, "window_range_inconsistent"
        sigma = measurement.get("bottom_sigma_mm")
        if sigma is not None and float(sigma) > MAX_BOTTOM_SIGMA_MM:
            return False, "window_sigma_too_large"
    return True, ""


def _after_release_failure(episode: dict[str, Any]) -> tuple[str, str] | None:
    after = episode.get("after_release")
    if not after or not after.get("present"):
        return None
    if not after.get("after_release"):
        return None
    if not after.get("source_valid", False):
        return None
    if after.get("association") == "outside_target":
        return FAILURE, "post_release_outside_target"
    return None


def classify_c(episode: dict[str, Any]) -> tuple[str, str]:
    """C: B plus short-window, timestamp, object–target and invalidation checks."""

    b_label, b_reason = classify_b(episode)
    measurement = episode.get("b_measurement")

    if b_label == FAILURE:
        return FAILURE, f"b_failure:{b_reason}"

    if b_label == SUCCESS:
        kind = measurement["kind"]
        window_ok, window_reason = _window_ok(measurement, kind)
        if not window_ok:
            if window_reason == "rebound":
                return FAILURE, "rebound_in_window"
            return UNKNOWN, window_reason
        timestamp_ok, timestamp_reason = _timestamp_ok(measurement)
        if not timestamp_ok:
            return UNKNOWN, timestamp_reason
        after_failure = _after_release_failure(episode)
        if after_failure:
            return after_failure
        object_ok, object_reason = _object_target_ok(measurement, kind)
        if not object_ok:
            if object_reason == "lateral_offset":
                return FAILURE, "lateral_offset"
            return UNKNOWN, object_reason
        return SUCCESS, f"b_success_plus_temporal:{b_reason}"

    # B returned unknown. If a measurement exists, use the same object–target
    # information to classify an unclassified over-insertion; otherwise use a
    # source-valid after-release association and never upgrade to success.
    if measurement:
        kind = measurement["kind"]
        object_ok, object_reason = _object_target_ok(measurement, kind)
        if not object_ok and object_reason == "lateral_offset":
            return FAILURE, "object_target_inconsistent"
        if kind == "depth":
            expected = float(measurement["expected_depth_m"]) * 1000.0
            tolerance = float(measurement["tolerance_m"]) * 1000.0
            bottom = float(measurement.get("bottom_mm", expected))
            if object_ok and bottom > expected + tolerance:
                return FAILURE, "rim_blocked_over_insertion"
    after_failure = _after_release_failure(episode)
    if after_failure:
        return after_failure
    after = episode.get("after_release")
    if after and after.get("present") and after.get("source_valid"):
        if after.get("association") == "inside_target":
            return UNKNOWN, "inside_target_without_b_measurement"
    return UNKNOWN, "no_valid_post_release_verdict"


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _rate(numerator: int, denominator: int) -> dict[str, Any]:
    if denominator == 0:
        return {
            "numerator": numerator,
            "denominator": denominator,
            "rate": None,
            "status": "NOT_ESTIMABLE",
        }
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": round(numerator / denominator, 4),
        "status": "estimated",
    }


def evaluate(episodes: list[dict[str, Any]]) -> dict[str, Any]:
    assessable = [episode for episode in episodes if episode.get("assessable")]
    negatives = [
        episode
        for episode in assessable
        if episode["ground_truth"]["label"] == FAILURE
    ]
    positives = [
        episode
        for episode in assessable
        if episode["ground_truth"]["label"] == SUCCESS
    ]
    formal = [
        episode
        for episode in assessable
        if episode["ground_truth"].get("independence") == "independent"
    ]

    classifiers = {
        "A": classify_a,
        "B": classify_b,
        "C": classify_c,
    }
    results: dict[str, Any] = {}
    verdicts: dict[str, dict[str, tuple[str, str]]] = {}
    for name, function in classifiers.items():
        verdicts[name] = {
            episode["episode_id"]: function(episode) for episode in assessable
        }

    for name in classifiers:
        labels = {key: value[0] for key, value in verdicts[name].items()}
        false_advance = sum(
            1
            for episode in negatives
            if labels[episode["episode_id"]] == SUCCESS
        )
        true_success = sum(
            1
            for episode in positives
            if labels[episode["episode_id"]] == SUCCESS
        )
        decided = sum(1 for label in labels.values() if label != UNKNOWN)
        negative_decided = sum(
            1
            for episode in negatives
            if labels[episode["episode_id"]] != UNKNOWN
        )
        unknown_count = sum(
            1 for label in labels.values() if label == UNKNOWN
        )
        latencies = [
            episode["latency_ms"]
            for episode in assessable
            if labels[episode["episode_id"]] != UNKNOWN
            and episode.get("latency_ms") is not None
        ]
        latency_missing = sum(
            1
            for episode in assessable
            if labels[episode["episode_id"]] != UNKNOWN
            and episode.get("latency_ms") is None
        )
        if name == "A":
            # A decides at command completion; the recorded post-retreat
            # measurement latency is not A's latency.
            latencies = [
                0.0
                for episode in assessable
                if labels[episode["episode_id"]] != UNKNOWN
            ]
            latency_missing = 0
        results[name] = {
            "false_advance": _rate(false_advance, len(negatives)),
            "true_success_recall": _rate(true_success, len(positives)),
            "decision_coverage": _rate(decided, len(assessable)),
            "negative_decision_coverage": _rate(negative_decided, len(negatives)),
            "unknown_rate": _rate(unknown_count, len(assessable)),
            "latency": {
                "p50_ms": percentile(latencies, 0.50),
                "p95_ms": percentile(latencies, 0.95),
                "n": len(latencies),
                "missing": latency_missing,
                "source": "episode latency_ms; A is 0 at command completion",
            },
        }

    paired = []
    for episode in assessable:
        episode_id = episode["episode_id"]
        paired.append(
            {
                "episode_id": episode_id,
                "ground_truth": episode["ground_truth"]["label"],
                "A": {"label": verdicts["A"][episode_id][0], "reason": verdicts["A"][episode_id][1]},
                "B": {"label": verdicts["B"][episode_id][0], "reason": verdicts["B"][episode_id][1]},
                "C": {"label": verdicts["C"][episode_id][0], "reason": verdicts["C"][episode_id][1]},
            }
        )

    formal_results = None
    if formal:
        formal_results = {
            "episodes": [episode["episode_id"] for episode in formal],
            "A": [classify_a(episode) for episode in formal],
            "B": [classify_b(episode) for episode in formal],
            "C": [classify_c(episode) for episode in formal],
        }

    counts = {
        "total_records": len(episodes),
        "assessable": len(assessable),
        "unassessable": len(episodes) - len(assessable),
        "positive": len(positives),
        "negative": len(negatives),
        "unknown_ground_truth": len(assessable) - len(positives) - len(negatives),
        "formal_independent": len(formal),
    }

    return {
        "counts": counts,
        "classifiers": results,
        "paired": paired,
        "formal_subset": formal_results,
        "formal_status": (
            "NOT_ESTIMABLE" if not formal else "estimated_on_independent_subset"
        ),
        "sample_target": {
            "positives_required": 30,
            "negatives_required": 30,
            "positives_actual": len(positives),
            "negatives_actual": len(negatives),
            "formal_conclusion": "inconclusive",
            "reason": (
                "the frozen set has no independent positives and five "
                "negatives; the 30/30 target is not met"
            ),
        },
    }


def evaluate_constructed(cases: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for case in cases:
        b_label, b_reason = classify_b(case)
        c_label, c_reason = classify_c(case)
        expected_b = case.get("expected_b")
        expected_c = case.get("expected_c")
        rows.append(
            {
                "case_id": case["case_id"],
                "evidence_class": case["evidence_class"],
                "expected_b": expected_b,
                "expected_c": expected_c,
                "B": {"label": b_label, "reason": b_reason},
                "C": {"label": c_label, "reason": c_reason},
                "B_match": expected_b is None or b_label == expected_b,
                "C_match": expected_c is None or c_label == expected_c,
            }
        )
    by_class: dict[str, dict[str, int]] = {}
    for row in rows:
        bucket = by_class.setdefault(
            row["evidence_class"], {"cases": 0, "B_match": 0, "C_match": 0}
        )
        bucket["cases"] += 1
        bucket["B_match"] += int(row["B_match"])
        bucket["C_match"] += int(row["C_match"])
    return {
        "cases": len(rows),
        "rows": rows,
        "by_class": by_class,
        "all_B_match": all(row["B_match"] for row in rows),
        "all_C_match": all(row["C_match"] for row in rows),
    }


def _self_test() -> None:
    depth = {
        "kind": "depth",
        "measured_depth_m": 0.00438,
        "expected_depth_m": 0.00446,
        "tolerance_m": 0.002,
    }
    assert _depth_rule(depth)[0] == SUCCESS
    assert _depth_rule(
        {**depth, "measured_depth_m": 0.0}
    )[0] == FAILURE
    assert _depth_rule(
        {**depth, "measured_depth_m": 0.0030}
    )[0] == SUCCESS  # 1.46 mm error <= 2 mm
    assert _depth_rule(
        {**depth, "measured_depth_m": 0.006715, "expected_depth_m": 0.004229}
    )[0] == UNKNOWN  # over-insertion is unclassified
    assert _depth_rule(
        {**depth, "measured_depth_m": 0.006058, "expected_depth_m": 0.004229}
    )[0] == SUCCESS  # 1.829 mm < 2 mm, the depth-only false advance

    contour = {
        "kind": "side_contour",
        "contour_drop_px": 68.0,
        "seated_min_drop_px": 54.0,
        "empty_max_drop_px": 15.0,
    }
    assert _side_contour_rule(contour)[0] == SUCCESS
    assert _side_contour_rule({**contour, "contour_drop_px": 44.0})[0] == FAILURE
    assert _side_contour_rule({**contour, "contour_drop_px": 24.0})[0] == FAILURE
    assert _side_contour_rule({**contour, "contour_drop_px": 0.0})[0] == FAILURE

    c_case = {
        "command_outcome": "COMPLETED",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.00438,
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "bottom_mm": 4.38,
            "dy_mm": -7.0,
            "width_mm": 116.7,
            "frames": 4,
            "window_span_ms": 133,
            "bottom_values_mm": [4.37, 4.40, 4.36, 4.37],
            "bottom_sigma_mm": 0.22,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp_class": "derived",
        },
        "after_release": None,
        "ground_truth": {"label": FAILURE, "independence": "convergent"},
    }
    assert classify_c(c_case)[0] == FAILURE
    assert classify_c({**c_case, "b_measurement": {**c_case["b_measurement"], "dy_mm": 0.0}})[0] == SUCCESS
    assert classify_c(
        {**c_case, "b_measurement": {**c_case["b_measurement"], "frames": 1}}
    )[0] == UNKNOWN
    assert classify_c(
        {**c_case, "b_measurement": {**c_case["b_measurement"], "window_span_ms": 5000}}
    )[0] == UNKNOWN
    assert classify_c(
        {**c_case, "b_measurement": {**c_case["b_measurement"], "bottom_sigma_mm": 2.0}}
    )[0] == UNKNOWN
    assert classify_c(
        {**c_case, "b_measurement": {**c_case["b_measurement"], "bottom_values_mm": [4.46, 4.46, 6.80, 6.80], "bottom_range_mm": 2.34}}
    )[0] == FAILURE

    after_case = {
        "command_outcome": "COMPLETED",
        "b_measurement": None,
        "after_release": {
            "present": True,
            "after_release": True,
            "source_valid": True,
            "association": "outside_target",
        },
        "ground_truth": {"label": FAILURE, "independence": "operator"},
    }
    assert classify_c(after_case)[0] == FAILURE
    assert classify_c(
        {**after_case, "after_release": {**after_case["after_release"], "source_valid": False}}
    )[0] == UNKNOWN
    print("self-test OK")


def render_markdown(
    results: dict[str, Any], constructed: dict[str, Any]
) -> str:
    lines = []
    counts = results["counts"]
    lines.append("# MVE-1 replay summary")
    lines.append("")
    lines.append(
        f"Records: {counts['total_records']} · assessable: {counts['assessable']} "
        f"· positive: {counts['positive']} · negative: {counts['negative']} "
        f"· unknown: {counts['unknown_ground_truth']} "
        f"· independent-GT: {counts['formal_independent']}"
    )
    lines.append("")
    lines.append("| Classifier | False advance | Recall | Coverage | Negative coverage | Unknown | p50 / p95 latency |")
    lines.append("|---|---|---|---|---|---|---|")
    for name in ("A", "B", "C"):
        item = results["classifiers"][name]
        fa = item["false_advance"]
        recall = item["true_success_recall"]
        coverage = item["decision_coverage"]
        negative = item["negative_decision_coverage"]
        unknown = item["unknown_rate"]
        latency = item["latency"]
        def fmt(rate: dict[str, Any]) -> str:
            if rate["denominator"] == 0:
                return "0/0 NOT_ESTIMABLE"
            return f"{rate['numerator']}/{rate['denominator']} ({rate['rate']:.1%})"
        p50 = "n/a" if latency["p50_ms"] is None else f"{latency['p50_ms']:.0f} ms"
        p95 = "n/a" if latency["p95_ms"] is None else f"{latency['p95_ms']:.0f} ms"
        lines.append(
            f"| {name} | {fmt(fa)} | {fmt(recall)} | {fmt(coverage)} | "
            f"{fmt(negative)} | {fmt(unknown)} | {p50} / {p95} "
            f"(n={latency['n']}, missing={latency['missing']}) |"
        )
    lines.append("")
    lines.append("## Paired verdicts")
    lines.append("")
    lines.append("| Episode | GT | A | B | C |")
    lines.append("|---|---|---|---|---|")
    for row in results["paired"]:
        lines.append(
            f"| {row['episode_id']} | {row['ground_truth']} | "
            f"{row['A']['label']} ({row['A']['reason']}) | "
            f"{row['B']['label']} ({row['B']['reason']}) | "
            f"{row['C']['label']} ({row['C']['reason']}) |"
        )
    lines.append("")
    lines.append("## Constructed / simulated state logic")
    lines.append("")
    lines.append("| Case | Class | Expected B | B | Expected C | C |")
    lines.append("|---|---|---|---|---|---|")
    for row in constructed["rows"]:
        def mark(value: bool) -> str:
            return "match" if value else "MISMATCH"
        lines.append(
            f"| {row['case_id']} | {row['evidence_class']} | "
            f"{row['expected_b']} | {row['B']['label']} ({mark(row['B_match'])}) | "
            f"{row['expected_c']} | {row['C']['label']} ({mark(row['C_match'])}) |"
        )
    lines.append("")
    lines.append(f"All B constructed matches: {constructed['all_B_match']}")
    lines.append(f"All C constructed matches: {constructed['all_C_match']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=Path, help="frozen episode JSONL")
    parser.add_argument("--constructed", type=Path, help="constructed JSONL")
    parser.add_argument("--json", type=Path, help="write the full result JSON")
    parser.add_argument("--markdown", type=Path, help="write a summary Markdown")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        _self_test()
        return 0
    if not args.episodes:
        parser.error("--episodes is required unless --self-test is used")

    episodes = load_jsonl(args.episodes)
    results = evaluate(episodes)
    payload: dict[str, Any] = {"episodes": results}
    if args.constructed:
        constructed = evaluate_constructed(load_jsonl(args.constructed))
        payload["constructed"] = constructed
    else:
        constructed = None

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    if args.markdown and constructed is not None:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(render_markdown(results, constructed), encoding="utf-8")

    print(render_markdown(results, constructed) if constructed else json.dumps(results, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
