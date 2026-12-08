#!/usr/bin/env python3
"""Compute the v2 camera-bus sync statistics from paired timestamps (offline).

The input is a JSONL file with one object per line, for example::

    {"camera_ns": 1000000000, "bus_ns": 1004000000}

or a CSV with a ``camera_ns,bus_ns`` header. Samples are counted by
**distinct original camera frames**: repeated rows for the same ``camera_ns``
count once (the first row for that frame is used), even if the repetition is
30 identical lines. Different camera
frames may pair to the same ``bus_ns`` when the bus rate is lower than the
camera rate; those are distinct samples. The tool computes the absolute offset
in milliseconds over the distinct frames, then reports the sample count,
median, p95 (nearest-rank) and maximum. It accepts the session only when:

- samples >= 30 distinct camera frames;
- p95_abs_ms <= 33.3 (one 30 fps camera frame);
- max_abs_ms <= 50.0 (one ~20 Hz bus sample).

A 10 s offset is rejected. The tool does not open a camera, DDS, device or
robot path; it only reads the supplied file. The output ``block`` is exactly
the ``time_quality.camera_bus_sync`` object for the v2 label manifest.

Usage::

    python3 -I scripts/sync_stats.py --pairs session/sync_pairs.jsonl \
        --method hardware-trigger --out session/sync_stats.json
    python3 -I scripts/sync_stats.py --self-test
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

MIN_SAMPLES = 30
P95_MAX_MS = 33.3
MAX_MAX_MS = 50.0
EPS = 1e-9


def _percentile_nearest_rank(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("empty values")
    rank = max(1, math.ceil(fraction * len(ordered)))
    return ordered[rank - 1]


def _parse_pairs(path: Path) -> list[tuple[int, int]]:
    text = path.read_text(encoding="utf-8").splitlines()
    lines = [line.strip() for line in text if line.strip() and not line.lstrip().startswith("#")]
    if not lines:
        raise ValueError("no timestamp pairs")
    pairs: list[tuple[int, int]] = []
    if lines[0].lower().replace(" ", "") == "camera_ns,bus_ns":
        lines = lines[1:]
        for line in lines:
            camera, bus = line.split(",")[:2]
            pairs.append((int(camera), int(bus)))
        return pairs
    for line in lines:
        row = json.loads(line)
        pairs.append((int(row["camera_ns"]), int(row["bus_ns"])))
    return pairs


def compute(pairs: list[tuple[int, int]], method: str) -> dict:
    if not isinstance(method, str) or not method.strip():
        raise ValueError("method must be non-empty")

    # Count distinct original camera frames. The first row for a camera_ns
    # wins; repeated rows are reported but do not enter the denominator.
    unique: list[tuple[int, int]] = []
    seen_camera: set[int] = set()
    duplicate_rows = 0
    for camera_ns, bus_ns in pairs:
        if camera_ns in seen_camera:
            duplicate_rows += 1
            continue
        seen_camera.add(camera_ns)
        unique.append((camera_ns, bus_ns))

    offsets = [abs(camera - bus) / 1e6 for camera, bus in unique]
    samples = len(offsets)
    median = statistics.median(offsets) if offsets else None
    p95 = _percentile_nearest_rank(offsets, 0.95) if offsets else None
    maximum = max(offsets) if offsets else None
    reasons: list[str] = []
    if samples < MIN_SAMPLES:
        reasons.append("samples_lt_30")
    if p95 is not None and p95 > P95_MAX_MS + EPS:
        reasons.append("p95_out_of_tolerance")
    if maximum is not None and maximum > MAX_MAX_MS + EPS:
        reasons.append("max_out_of_tolerance")
    accepted = not reasons and samples >= MIN_SAMPLES
    return {
        "schema": "jcheng.pcp_camera_bus_sync.v1",
        "read_only": True,
        "method": method,
        "accepted": accepted,
        "reasons": reasons,
        "input_rows": len(pairs),
        "unique_camera_frames": samples,
        "duplicate_camera_rows": duplicate_rows,
        "block": {
            "status": "measured",
            "method": method,
            "samples": samples,
            "median_abs_ms": round(median, 3) if median is not None else None,
            "p95_abs_ms": round(p95, 3) if p95 is not None else None,
            "max_abs_ms": round(maximum, 3) if maximum is not None else None,
        },
        "thresholds": {
            "min_samples": MIN_SAMPLES,
            "p95_abs_max_ms": P95_MAX_MS,
            "max_abs_max_ms": MAX_MAX_MS,
        },
    }


def run_self_test() -> dict:
    cases = []
    good = [
        (1_000_000_000 + index * 33_000_000, 1_000_000_000 + index * 33_000_000 + index * 1_000_000)
        for index in range(30)
    ]
    good_result = compute(good, "hardware-trigger")
    assert good_result["accepted"], good_result
    assert good_result["block"]["samples"] == 30
    cases.append("30 distinct camera frames, offsets 0-29 ms: accepted")

    repeated_result = compute([good[0]] * 30, "hardware-trigger")
    assert not repeated_result["accepted"]
    assert "samples_lt_30" in repeated_result["reasons"]
    assert repeated_result["block"]["samples"] == 1
    assert repeated_result["input_rows"] == 30
    assert repeated_result["duplicate_camera_rows"] == 29
    cases.append("one timestamp pair repeated 30 times: samples=1, rejected")

    shared_bus = [(1_000_000_000 + index * 1_000_000, 1_000_000_000) for index in range(30)]
    shared_bus_result = compute(shared_bus, "hardware-trigger")
    assert shared_bus_result["accepted"], shared_bus_result
    assert shared_bus_result["block"]["samples"] == 30
    cases.append("30 distinct camera frames sharing one bus sample: accepted")

    outlier = list(good)
    outlier[-1] = (outlier[-1][0], outlier[-1][1] - 10_000_000_000)
    outlier_result = compute(outlier, "hardware-trigger")
    assert not outlier_result["accepted"]
    assert "max_out_of_tolerance" in outlier_result["reasons"]
    cases.append("30 distinct frames with a 10 s offset: rejected")

    short_result = compute(good[:29], "hardware-trigger")
    assert not short_result["accepted"]
    assert "samples_lt_30" in short_result["reasons"]
    cases.append("29 distinct frames: rejected")

    slow = [(1_000_000_000 + index * 33_000_000, 1_000_000_000 + index * 33_000_000 + 60_000_000) for index in range(30)]
    slow_result = compute(slow, "hardware-trigger")
    assert not slow_result["accepted"]
    assert "p95_out_of_tolerance" in slow_result["reasons"]
    cases.append("30 distinct frames all at 60 ms: rejected")

    return {
        "synthetic": True,
        "passed": True,
        "cases": cases,
        "valid_result": good_result,
        "repeated_result": repeated_result,
        "shared_bus_result": shared_bus_result,
        "outlier_result": outlier_result,
        "short_result": short_result,
        "slow_result": slow_result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path)
    parser.add_argument("--method", type=str)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        report = run_self_test()
        text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text + "\n", encoding="utf-8")
        print(f"self-test OK: {len(report['cases'])} cases; valid block={report['valid_result']['block']}")
        return 0

    if args.pairs is None or not args.method:
        parser.error("--pairs and --method are required unless --self-test is used")
    try:
        report = compute(_parse_pairs(args.pairs), args.method)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"cannot compute sync statistics: {error}", file=sys.stderr)
        return 2

    text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(
        "accepted={accepted} rows={rows} unique_frames={unique} duplicates={dupes} "
        "median={median} p95={p95} max={max} reasons={reasons}".format(
            accepted=report["accepted"],
            rows=report["input_rows"],
            unique=report["unique_camera_frames"],
            dupes=report["duplicate_camera_rows"],
            median=report["block"]["median_abs_ms"],
            p95=report["block"]["p95_abs_ms"],
            max=report["block"]["max_abs_ms"],
            reasons=report["reasons"],
        )
    )
    return 0 if report["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
