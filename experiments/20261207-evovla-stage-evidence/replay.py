#!/usr/bin/env python3
"""Deterministic replay for the MVE-1 tray-stage evidence experiment.

Groups:

* A — command completion is success.
* B — the original single-measurement geometric postcondition
  (`verification.verify_insertion` v0.2.0 depth/side-contour branches).
* B+spatial — B plus lateral offset and the post-release object–target
  association. It shares the spatial rule, thresholds and observation source
  with the temporal group.
* B+spatial+temporal — the spatial group plus the short-window stability,
  timestamp validity and invalidation checks.

The B rule is a verbatim copy of the provider branches pinned in
`data/sources.json`. The spatial and temporal rules are pre-registered in
`design_followup.md`. No classifier sees the ground-truth label. Standard
library only; no device, DDS, gateway, camera or motion path.

The v1 replay snapshot (commit 1cfd999) is kept in
`tools/replay_v1_snapshot.py`; `reproduce.sh` uses it for the original result.

Usage:
    python3 replay.py --episodes data/episodes.jsonl \
        --constructed data/constructed.jsonl \
        --json data/replay_results_v2.json \
        --markdown data/replay_summary_v2.md
    python3 replay.py --self-test
"""

from __future__ import annotations

import argparse
import json
import math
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

DISPLAY = {
    "A": "A (command completion)",
    "B": "B (original single-point geometric)",
    "spatial": "B+spatial",
    "temporal": "B+spatial+temporal",
}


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


def _finite_float(value: Any) -> float | None:
    """Return a finite float, or None for missing, malformed, NaN or infinity."""

    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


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


def _lateral_check(measurement: dict[str, Any]) -> tuple[str, str]:
    """Validate the lateral offset before a depth-mode success can stand.

    Depth mode is the only mode that carries `dy_mm`. A missing or non-finite
    lateral offset cannot prove a seated state, so it is `unknown` unless a
    separate valid failure observation (the post-release association) already
    decided the episode.
    """

    if measurement.get("kind") != "depth":
        return "ok", ""
    raw = measurement.get("dy_mm")
    if raw is None:
        return UNKNOWN, "lateral_missing"
    lateral = _finite_float(raw)
    if lateral is None:
        return UNKNOWN, "lateral_non_finite"
    if abs(lateral) > MAX_LATERAL_MM:
        return FAILURE, "lateral_offset"
    return "ok", ""


def _object_target_ok(measurement: dict[str, Any]) -> tuple[bool, str]:
    """Object/target presence and width, used by the over-insertion branch."""

    if not measurement.get("object_present", False):
        return False, "object_missing"
    if not measurement.get("target_visible", False):
        return False, "target_not_visible"
    width = measurement.get("width_mm")
    if width is not None:
        width_value = _finite_float(width)
        if width_value is None:
            return False, "width_non_finite"
        if not (WIDTH_MIN_MM <= width_value <= WIDTH_MAX_MM):
            return False, "width_out_of_range"
    return True, ""


def _temporal_validity(measurement: dict[str, Any]) -> tuple[bool, str]:
    """Invalidation checks owned by the temporal group."""

    if not measurement.get("object_present", False):
        return False, "object_missing"
    if not measurement.get("target_visible", False):
        return False, "target_not_visible"
    if measurement.get("scene_shift", False):
        return False, "scene_shift"
    if measurement.get("mask_fragmented", False):
        return False, "mask_fragmented"
    return True, ""


def _timestamp_ok(measurement: dict[str, Any]) -> tuple[bool, str]:
    if measurement.get("timestamp_class") not in ("captured", "derived"):
        return False, "timestamp_invalid"
    if not measurement.get("after_release"):
        return False, "not_after_release"
    return True, ""


def _window_ok(measurement: dict[str, Any], kind: str) -> tuple[bool, str]:
    """The short-window validity and rebound check.

    A negative or non-finite span is invalid. It must not silently pass as a
    valid window. The `window_span_ms` value is the span of the evidence frames
    themselves; it is not the elapsed time from release.
    """

    frames = _finite_float(measurement.get("frames"))
    if frames is None:
        return False, "window_frames_non_finite"
    if frames < 2:
        return False, "window_needs_two_frames"
    raw_span = measurement.get("window_span_ms")
    if raw_span is None:
        return False, "window_span_missing"
    span = _finite_float(raw_span)
    if span is None:
        return False, "window_span_non_finite"
    if span < 0:
        return False, "window_span_negative"
    if span > MAX_WINDOW_MS:
        return False, "window_span_too_long"
    if kind == "depth":
        bottom_values = measurement.get("bottom_values_mm") or []
        if bottom_values:
            numbers = []
            for value in bottom_values:
                number = _finite_float(value)
                if number is None:
                    return False, "window_values_non_finite"
                numbers.append(number)
            expected = _finite_float(measurement.get("expected_depth_m"))
            tolerance = _finite_float(measurement.get("tolerance_m"))
            if expected is None or tolerance is None:
                return False, "window_depth_reference_invalid"
            expected_mm = expected * 1000.0
            tolerance_mm = tolerance * 1000.0
            last = numbers[-1]
            span_mm = max(numbers) - min(numbers)
            if span_mm > MAX_BOTTOM_RANGE_MM:
                if last > expected_mm + tolerance_mm:
                    return False, "rebound"
                return False, "window_range_inconsistent"
        raw_sigma = measurement.get("bottom_sigma_mm")
        if raw_sigma is not None:
            sigma = _finite_float(raw_sigma)
            if sigma is None:
                return False, "window_sigma_non_finite"
            if sigma > MAX_BOTTOM_SIGMA_MM:
                return False, "window_sigma_too_large"
    return True, ""


def _after_release_verdict(
    episode: dict[str, Any],
) -> tuple[str, str] | None:
    """The source-valid post-release object–target association, if present."""

    after = episode.get("after_release")
    if not after or not after.get("present"):
        return None
    if not after.get("after_release"):
        return None
    if not after.get("source_valid", False):
        return None
    association = after.get("association")
    if association == "outside_target":
        return FAILURE, "post_release_outside_target"
    if association == "inside_target":
        return SUCCESS, "post_release_inside_target"
    if association in ("ambiguous", "target_not_visible", "object_not_visible"):
        return UNKNOWN, "post_release_association_ambiguous"
    return UNKNOWN, "post_release_association_unknown"


def classify_spatial(episode: dict[str, Any]) -> tuple[str, str]:
    """B+spatial: B plus lateral offset and object–target association."""

    b_label, _b_reason = classify_b(episode)
    measurement = episode.get("b_measurement")

    if b_label == FAILURE:
        return FAILURE, "b_failure"

    if b_label == SUCCESS:
        if not measurement:
            return UNKNOWN, "measurement_missing_after_success"
        after = _after_release_verdict(episode)
        if after and after[0] == FAILURE:
            return after
        lateral_status, lateral_reason = _lateral_check(measurement)
        if lateral_status == FAILURE:
            return FAILURE, lateral_reason
        if lateral_status == UNKNOWN:
            return UNKNOWN, lateral_reason
        if after and after[0] == UNKNOWN:
            return after
        if after and after[0] == SUCCESS:
            return SUCCESS, "spatial_confirmation"
        return SUCCESS, "spatial_success"

    # B returned unknown. A source-valid outside-target association is a
    # failure; the same depth measurement can also expose an over-insertion or
    # a valid lateral over-threshold. The spatial group never upgrades an
    # unknown B to success.
    after = _after_release_verdict(episode)
    if after and after[0] == FAILURE:
        return after
    if measurement:
        if measurement.get("kind") == "depth":
            object_ok, _object_reason = _object_target_ok(measurement)
            if object_ok:
                expected = _finite_float(measurement.get("expected_depth_m"))
                tolerance = _finite_float(measurement.get("tolerance_m"))
                bottom = _finite_float(measurement.get("bottom_mm"))
                if expected is not None and tolerance is not None and bottom is not None:
                    if bottom > expected * 1000.0 + tolerance * 1000.0:
                        return FAILURE, "rim_blocked_over_insertion"
            lateral_status, lateral_reason = _lateral_check(measurement)
            if lateral_status == FAILURE:
                return FAILURE, lateral_reason
            if lateral_status == UNKNOWN:
                return UNKNOWN, lateral_reason
    if after and after[0] == SUCCESS:
        return UNKNOWN, "inside_target_without_b_measurement"
    if after and after[0] == UNKNOWN:
        return after
    return UNKNOWN, "no_valid_spatial_verdict"


def classify_temporal(episode: dict[str, Any]) -> tuple[str, str]:
    """B+spatial+temporal: the spatial verdict plus the temporal validity.

    The temporal group only changes a spatial success: it may turn it into a
    rebound failure or an unknown for an invalid window, timestamp or mask. It
    never upgrades a spatial failure or unknown. An MVE-2 import may carry a
    `mve2.validation` / `mve2.timing` precondition (capture time source, clock
    conversion, calibration, per-frame depth sequence, release/frame
    comparability and the 2.0 s window); any invalid validation returns unknown
    before the spatial verdict. MVE-1 records have no `mve2` field and are
    unchanged.
    """

    mve2 = episode.get("mve2") or {}
    validation = mve2.get("validation") or {}
    if validation and validation.get("status") != "valid":
        return UNKNOWN, validation.get("reason", "validation_invalid")
    timing = mve2.get("timing") or {}
    if timing and not timing.get("valid", True):
        return UNKNOWN, timing.get("reason", "timing_invalid")

    spatial_label, spatial_reason = classify_spatial(episode)
    if spatial_label != SUCCESS:
        return spatial_label, f"spatial:{spatial_reason}"

    measurement = episode.get("b_measurement")
    if not measurement:
        return UNKNOWN, "measurement_missing_after_spatial_success"
    kind = measurement.get("kind")
    window_ok, window_reason = _window_ok(measurement, kind)
    if not window_ok:
        if window_reason == "rebound":
            return FAILURE, "rebound_in_window"
        return UNKNOWN, window_reason
    timestamp_ok, timestamp_reason = _timestamp_ok(measurement)
    if not timestamp_ok:
        return UNKNOWN, timestamp_reason
    validity_ok, validity_reason = _temporal_validity(measurement)
    if not validity_ok:
        return UNKNOWN, validity_reason
    return SUCCESS, "spatial_success_window_ok"


# Backward-compatible name for the original C result snapshot.
classify_c = classify_temporal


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


def _change_label(b_label: str, s_label: str, t_label: str) -> str:
    changes = []
    if b_label != s_label:
        changes.append("spatial")
    if s_label != t_label:
        changes.append("temporal")
    return "+".join(changes) if changes else "none"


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
        "spatial": classify_spatial,
        "temporal": classify_temporal,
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
    spatial_changes = 0
    temporal_changes = 0
    for episode in assessable:
        episode_id = episode["episode_id"]
        b_label = verdicts["B"][episode_id][0]
        s_label = verdicts["spatial"][episode_id][0]
        t_label = verdicts["temporal"][episode_id][0]
        changed_by = _change_label(b_label, s_label, t_label)
        spatial_changes += int("spatial" in changed_by)
        temporal_changes += int("temporal" in changed_by)
        paired.append(
            {
                "episode_id": episode_id,
                "ground_truth": episode["ground_truth"]["label"],
                "A": {
                    "label": verdicts["A"][episode_id][0],
                    "reason": verdicts["A"][episode_id][1],
                },
                "B": {
                    "label": b_label,
                    "reason": verdicts["B"][episode_id][1],
                },
                "spatial": {
                    "label": s_label,
                    "reason": verdicts["spatial"][episode_id][1],
                },
                "temporal": {
                    "label": t_label,
                    "reason": verdicts["temporal"][episode_id][1],
                },
                "changed_by": changed_by,
            }
        )

    formal_results = None
    if formal:
        formal_results = {
            "episodes": [episode["episode_id"] for episode in formal],
            "A": [classify_a(episode) for episode in formal],
            "B": [classify_b(episode) for episode in formal],
            "spatial": [classify_spatial(episode) for episode in formal],
            "temporal": [classify_temporal(episode) for episode in formal],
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
        "change_counts": {
            "historical_spatial_changes": spatial_changes,
            "historical_temporal_changes": temporal_changes,
        },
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


# The constructed cases were frozen in the original commit with `expected_b`
# and `expected_c`; the spatial expectation is derived from the same case
# definitions and is kept here so the original frozen JSONL is not rewritten.
EXPECTED_SPATIAL = {
    "constructed-side-seated-single": SUCCESS,
    "constructed-side-seated-window": SUCCESS,
    "constructed-side-rim44": FAILURE,
    "constructed-side-rim24": FAILURE,
    "constructed-side-empty": FAILURE,
    "sim-slot-center": SUCCESS,
    "sim-slot-offset2mm": FAILURE,
    "sim-demo-chain": FAILURE,
    "synthetic-seated-stable": SUCCESS,
    "synthetic-rebound": SUCCESS,
    "synthetic-stale": SUCCESS,
    "synthetic-occluded": SUCCESS,
}


def evaluate_constructed(cases: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for case in cases:
        b_label, b_reason = classify_b(case)
        s_label, s_reason = classify_spatial(case)
        t_label, t_reason = classify_temporal(case)
        expected_b = case.get("expected_b")
        expected_spatial = EXPECTED_SPATIAL.get(case["case_id"])
        expected_temporal = case.get("expected_c")
        rows.append(
            {
                "case_id": case["case_id"],
                "evidence_class": case["evidence_class"],
                "expected_b": expected_b,
                "expected_spatial": expected_spatial,
                "expected_temporal": expected_temporal,
                "B": {"label": b_label, "reason": b_reason},
                "spatial": {"label": s_label, "reason": s_reason},
                "temporal": {"label": t_label, "reason": t_reason},
                "B_match": expected_b is None or b_label == expected_b,
                "spatial_match": (
                    expected_spatial is None or s_label == expected_spatial
                ),
                "temporal_match": (
                    expected_temporal is None or t_label == expected_temporal
                ),
                "changed_by": _change_label(b_label, s_label, t_label),
            }
        )
    by_class: dict[str, dict[str, int]] = {}
    for row in rows:
        bucket = by_class.setdefault(
            row["evidence_class"],
            {"cases": 0, "B_match": 0, "spatial_match": 0, "temporal_match": 0},
        )
        bucket["cases"] += 1
        bucket["B_match"] += int(row["B_match"])
        bucket["spatial_match"] += int(row["spatial_match"])
        bucket["temporal_match"] += int(row["temporal_match"])
    return {
        "cases": len(rows),
        "rows": rows,
        "by_class": by_class,
        "all_B_match": all(row["B_match"] for row in rows),
        "all_spatial_match": all(row["spatial_match"] for row in rows),
        "all_temporal_match": all(row["temporal_match"] for row in rows),
        "change_counts": {
            "spatial_changes": sum(
                int("spatial" in row["changed_by"]) for row in rows
            ),
            "temporal_changes": sum(
                int("temporal" in row["changed_by"]) for row in rows
            ),
        },
    }


def _self_test() -> None:
    depth = {
        "kind": "depth",
        "measured_depth_m": 0.00438,
        "expected_depth_m": 0.00446,
        "tolerance_m": 0.002,
    }
    assert _depth_rule(depth)[0] == SUCCESS
    assert _depth_rule({**depth, "measured_depth_m": 0.0})[0] == FAILURE
    assert _depth_rule({**depth, "measured_depth_m": 0.0030})[0] == SUCCESS
    assert _depth_rule(
        {**depth, "measured_depth_m": 0.006715, "expected_depth_m": 0.004229}
    )[0] == UNKNOWN
    assert _depth_rule(
        {**depth, "measured_depth_m": 0.006058, "expected_depth_m": 0.004229}
    )[0] == SUCCESS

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

    valid = {
        "command_outcome": "COMPLETED",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.00446,
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "width_mm": 128.0,
            "frames": 4,
            "window_span_ms": 133,
            "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
            "bottom_sigma_mm": 0.05,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp_class": "captured",
        },
        "after_release": None,
        "ground_truth": {"label": SUCCESS, "independence": "independent"},
    }
    # Valid seated path: B and the two derived groups agree.
    assert classify_b(valid)[0] == SUCCESS
    assert classify_spatial(valid)[0] == SUCCESS
    assert classify_temporal(valid)[0] == SUCCESS

    # Valid lateral over-threshold: both derived groups fail; the spatial
    # failure is not converted into a temporal unknown.
    lateral = {
        **valid,
        "b_measurement": {
            **valid["b_measurement"],
            "dy_mm": -7.0,
            "bottom_mm": 4.38,
            "bottom_values_mm": [4.37, 4.40, 4.36, 4.37],
            "bottom_sigma_mm": 0.22,
        },
        "ground_truth": {"label": FAILURE, "independence": "convergent"},
    }
    assert classify_b(lateral)[0] == SUCCESS
    assert classify_spatial(lateral) == (FAILURE, "lateral_offset")
    assert classify_temporal(lateral)[0] == FAILURE

    # Regression 1: depth mode without dy_mm. Before the fix C returned
    # success; now it must be unknown, not success.
    missing_dy = {
        **valid,
        "b_measurement": {
            key: value
            for key, value in valid["b_measurement"].items()
            if key != "dy_mm"
        },
    }
    assert classify_spatial(missing_dy) == (UNKNOWN, "lateral_missing")
    assert classify_temporal(missing_dy) == (UNKNOWN, "spatial:lateral_missing")

    # Regression 2: dy_mm is NaN. abs(nan) > 3 is false, so the old code
    # skipped the lateral check and returned success.
    nan_dy = {
        **valid,
        "b_measurement": {**valid["b_measurement"], "dy_mm": float("nan")},
    }
    assert classify_spatial(nan_dy) == (UNKNOWN, "lateral_non_finite")
    assert classify_temporal(nan_dy) == (UNKNOWN, "spatial:lateral_non_finite")

    # Regression 3: a negative window span. int(-1) > 2000 is false, so the
    # old window check passed.
    negative_window = {
        **valid,
        "b_measurement": {**valid["b_measurement"], "window_span_ms": -1},
    }
    assert classify_spatial(negative_window)[0] == SUCCESS
    assert classify_temporal(negative_window) == (UNKNOWN, "window_span_negative")

    # A negative window must not hide an otherwise valid lateral failure.
    negative_window_with_lateral = {
        **lateral,
        "b_measurement": {**lateral["b_measurement"], "window_span_ms": -1},
    }
    assert classify_spatial(negative_window_with_lateral)[0] == FAILURE
    assert classify_temporal(negative_window_with_lateral)[0] == FAILURE

    # Window, timestamp and invalidation regressions.
    assert classify_temporal(
        {**valid, "b_measurement": {**valid["b_measurement"], "frames": 1}}
    )[0] == UNKNOWN
    assert classify_temporal(
        {**valid, "b_measurement": {**valid["b_measurement"], "window_span_ms": 5000}}
    )[0] == UNKNOWN
    assert classify_temporal(
        {**valid, "b_measurement": {**valid["b_measurement"], "bottom_sigma_mm": 2.0}}
    )[0] == UNKNOWN
    assert classify_temporal(
        {
            **valid,
            "b_measurement": {
                **valid["b_measurement"],
                "bottom_values_mm": [4.46, 4.46, 6.80, 6.80],
            },
        }
    )[0] == FAILURE
    assert classify_temporal(
        {**valid, "b_measurement": {**valid["b_measurement"], "target_visible": False}}
    )[0] == UNKNOWN
    assert classify_temporal(
        {**valid, "b_measurement": {**valid["b_measurement"], "mask_fragmented": True}}
    )[0] == UNKNOWN
    assert classify_temporal(
        {**valid, "b_measurement": {**valid["b_measurement"], "timestamp_class": "absent"}}
    )[0] == UNKNOWN

    # After-release association and the no-upgrade rule.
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
    assert classify_spatial(after_case)[0] == FAILURE
    assert classify_temporal(after_case)[0] == FAILURE
    assert classify_temporal(
        {**after_case, "after_release": {**after_case["after_release"], "source_valid": False}}
    )[0] == UNKNOWN
    assert classify_spatial(
        {
            **after_case,
            "after_release": {**after_case["after_release"], "association": "inside_target"},
        }
    )[0] == UNKNOWN

    print("self-test OK")


def _fmt_rate(rate: dict[str, Any]) -> str:
    if rate["denominator"] == 0:
        return "0/0 NOT_ESTIMABLE"
    return f"{rate['numerator']}/{rate['denominator']} ({rate['rate']:.1%})"


def _fmt_latency(latency: dict[str, Any]) -> str:
    p50 = "n/a" if latency["p50_ms"] is None else f"{latency['p50_ms']:.0f} ms"
    p95 = "n/a" if latency["p95_ms"] is None else f"{latency['p95_ms']:.0f} ms"
    return f"{p50} / {p95} (n={latency['n']}, missing={latency['missing']})"


def render_markdown(
    results: dict[str, Any], constructed: dict[str, Any]
) -> str:
    lines = []
    counts = results["counts"]
    lines.append("# MVE-1 v2 replay summary — B / B+spatial / B+spatial+temporal")
    lines.append("")
    lines.append(
        f"Records: {counts['total_records']} · assessable: {counts['assessable']} "
        f"· positive: {counts['positive']} · negative: {counts['negative']} "
        f"· unknown: {counts['unknown_ground_truth']} "
        f"· independent-GT: {counts['formal_independent']}"
    )
    lines.append("")
    lines.append(
        "| Classifier | False advance | Recall | Coverage | Negative coverage | Unknown | p50 / p95 latency |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for name in ("A", "B", "spatial", "temporal"):
        item = results["classifiers"][name]
        lines.append(
            f"| {DISPLAY[name]} | {_fmt_rate(item['false_advance'])} | "
            f"{_fmt_rate(item['true_success_recall'])} | "
            f"{_fmt_rate(item['decision_coverage'])} | "
            f"{_fmt_rate(item['negative_decision_coverage'])} | "
            f"{_fmt_rate(item['unknown_rate'])} | "
            f"{_fmt_latency(item['latency'])} |"
        )
    lines.append("")
    lines.append("## Paired verdicts and change attribution")
    lines.append("")
    lines.append(
        "| Episode | GT | A | B | B+spatial | B+spatial+temporal | Changed by |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for row in results["paired"]:
        lines.append(
            f"| {row['episode_id']} | {row['ground_truth']} | "
            f"{row['A']['label']} ({row['A']['reason']}) | "
            f"{row['B']['label']} ({row['B']['reason']}) | "
            f"{row['spatial']['label']} ({row['spatial']['reason']}) | "
            f"{row['temporal']['label']} ({row['temporal']['reason']}) | "
            f"{row['changed_by']} |"
        )
    lines.append("")
    lines.append(
        f"Historical episodes where spatial evidence changed B: "
        f"{results['change_counts']['historical_spatial_changes']}."
    )
    lines.append(
        f"Historical episodes where temporal evidence changed B+spatial: "
        f"{results['change_counts']['historical_temporal_changes']}."
    )
    lines.append("")
    lines.append("## Constructed / simulated state logic")
    lines.append("")
    lines.append(
        "| Case | Class | B (expected) | B+spatial (expected) | "
        "B+spatial+temporal (expected) | Changed by |"
    )
    lines.append("|---|---|---|---|---|---|")
    for row in constructed["rows"]:
        def mark(match: bool, expected: str | None) -> str:
            label = f"expected {expected}" if expected else "no expectation"
            return f"{'match' if match else 'MISMATCH'}; {label}"

        lines.append(
            f"| {row['case_id']} | {row['evidence_class']} | "
            f"{row['B']['label']} ({mark(row['B_match'], row['expected_b'])}) | "
            f"{row['spatial']['label']} "
            f"({mark(row['spatial_match'], row['expected_spatial'])}) | "
            f"{row['temporal']['label']} "
            f"({mark(row['temporal_match'], row['expected_temporal'])}) | "
            f"{row['changed_by']} |"
        )
    lines.append("")
    lines.append(
        f"Constructed cases where spatial evidence changed B: "
        f"{constructed['change_counts']['spatial_changes']}."
    )
    lines.append(
        f"Constructed cases where temporal evidence changed B+spatial: "
        f"{constructed['change_counts']['temporal_changes']}."
    )
    lines.append("")
    lines.append(
        "B matches: "
        f"{constructed['all_B_match']}; spatial matches: "
        f"{constructed['all_spatial_match']}; temporal matches: "
        f"{constructed['all_temporal_match']}."
    )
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
