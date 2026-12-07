#!/usr/bin/env python3
"""Read-only data audit for the PixelCodePolicy retention MVE.

This script only reads. It never writes into a dataset or an evidence
directory, never opens a camera, DDS topic, serial port or robot, and never
labels a trial. It answers one question: can the existing PiPER material
support a paired retention replay (A / B / C), or is the data gate unmet?

It reports, per episode:

- frame, image and measured-state counts and their agreement;
- frame/measurement timestamp monotonicity and index-wise skew;
- the measured state copied into the frame record versus the bus measurement;
- gripper jaw travel (the A-group diagnostic signal), the first close and an
  optional lift proxy;
- the label fields that exist (``outcome``, ``labels``) and the object
  identity fields (none today).

It also scans evidence directories for trial artefacts and label-like JSON
keys without copying their content.

Usage:

    python3 audit_data.py --dataset <native-dataset-root> \
        --quality <quality-report.json> \
        --evidence <jcheng-system evidence root> \
        --servo <servo session root> \
        --out data/audit.json

The JSON output is deterministic for the same inputs.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

GRIPPER_INDEX = 6
JOINT2_INDEX = 1
CLOSE_OPEN_THRESHOLD_M = 0.05
PLATEAU_BAND_M = 0.002
PRE_CLOSE_WINDOW_NS = 3_000_000_000
POST_CLOSE_WINDOW_NS = 2_000_000_000
LIFT_WINDOW_NS = 3_000_000_000
LIFT_JOINT2_RAD = 0.10
EMPTY_CLOSE_M = 0.010
LABEL_KEYS = (
    "outcome",
    "labels",
    "retained",
    "retention",
    "slip",
    "slipped",
    "seated",
    "insert_ok",
    "held",
)


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _max_abs_diff(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return float("inf")
    return max((abs(a - b) for a, b in zip(left, right)), default=0.0)


def _display(path: Path, prefixes: list[tuple[str, str]]) -> str:
    """Replace a local prefix with a stable label for the public record."""
    text = str(path)
    for label, prefix in sorted(prefixes, key=lambda item: len(item[1]), reverse=True):
        prefix = prefix.rstrip("/")
        if text == prefix:
            return label
        if text.startswith(prefix + "/"):
            return label + text[len(prefix):]
    return text


def _label_keys(node: Any, depth: int = 0) -> set[str]:
    """Collect label-like keys without reading values into the report."""
    found: set[str] = set()
    if depth > 2:
        return found
    if isinstance(node, dict):
        for key, value in node.items():
            if key in LABEL_KEYS:
                found.add(key)
            found |= _label_keys(value, depth + 1)
    elif isinstance(node, list):
        for item in node[:5]:
            found |= _label_keys(item, depth + 1)
    return found


def audit_episode(episode_dir: Path) -> dict:
    meta = _read_json(episode_dir / "meta.json")
    frames = _read_jsonl(episode_dir / "frames.jsonl")
    measurements = _read_jsonl(episode_dir / "measurements.jsonl")

    images = episode_dir / "images"
    camera_dirs = sorted(p.name for p in images.iterdir() if p.is_dir())
    image_counts = {name: len(list((images / name).glob("*.png"))) for name in camera_dirs}

    stamps = [int(frame["observation"]["images"]["top"]["stamp_ns"]) for frame in frames]
    measurement_stamps = [int(row["t_ns"]) for row in measurements]
    state_from_frame = [list(frame["observation"]["state"]) for frame in frames]
    state_from_bus = [list(row["positions_rad"]) for row in measurements]

    skew_ns = (
        max(abs(a - b) for a, b in zip(stamps, measurement_stamps))
        if len(stamps) == len(measurement_stamps)
        else None
    )
    state_diff = (
        max(
            (_max_abs_diff(a, b) for a, b in zip(state_from_frame, state_from_bus)),
            default=0.0,
        )
        if len(state_from_frame) == len(state_from_bus)
        else float("inf")
    )

    gripper = [row[GRIPPER_INDEX] for row in state_from_frame]
    gripper_min = min(gripper)
    gripper_max = max(gripper)

    # A grasp is a close that starts from an open jaw and settles on a
    # plateau. The plateau is set by the object, not by the jaw zero.
    close_index = None
    for index, value in enumerate(gripper):
        if value >= CLOSE_OPEN_THRESHOLD_M:
            continue
        prior = [
            sample
            for sample, stamp in zip(gripper, stamps)
            if 0 <= stamps[index] - stamp <= PRE_CLOSE_WINDOW_NS
        ]
        if prior and max(prior) > CLOSE_OPEN_THRESHOLD_M:
            close_index = index
            break

    plateau_m = None
    close_travel_mm = None
    release_after_grasp = None
    lift_proxy = None
    if close_index is not None:
        close_ns = stamps[close_index]
        after = [
            value
            for value, stamp in zip(gripper, stamps)
            if 0 <= stamp - close_ns <= POST_CLOSE_WINDOW_NS
        ]
        if after:
            local_min = min(after)
            plateau_frames = [
                value for value in after if value <= local_min + PLATEAU_BAND_M
            ]
            plateau_m = statistics.median(plateau_frames)
            before = [
                value
                for value, stamp in zip(gripper, stamps)
                if 0 <= close_ns - stamp <= PRE_CLOSE_WINDOW_NS
            ]
            if before:
                close_travel_mm = round((max(before) - plateau_m) * 1000.0, 3)
            release_after_grasp = any(
                value > plateau_m + 2 * PLATEAU_BAND_M
                for value, stamp in zip(gripper, stamps)
                if stamp - close_ns > POST_CLOSE_WINDOW_NS
            )
        window = [
            frame[JOINT2_INDEX]
            for stamp, frame in zip(stamps, state_from_frame)
            if 0 <= stamp - close_ns <= LIFT_WINDOW_NS
        ]
        if window:
            lift_proxy = max(window) - min(window)

    monotonic = all(b > a for a, b in zip(stamps, stamps[1:]))
    measurement_monotonic = all(
        b > a for a, b in zip(measurement_stamps, measurement_stamps[1:])
    )
    counts_agree = (
        meta.get("frames") == len(frames) == len(measurements)
        and all(count == len(frames) for count in image_counts.values())
    )

    return {
        "episode_id": meta.get("episode_id", episode_dir.name),
        "task": meta.get("task"),
        "outcome": meta.get("outcome"),
        "labels": meta.get("labels"),
        "frames_meta": meta.get("frames"),
        "frames_lines": len(frames),
        "measurements_lines": len(measurements),
        "image_counts": image_counts,
        "counts_agree": counts_agree,
        "stamps_monotonic": monotonic,
        "measurement_stamps_monotonic": measurement_monotonic,
        "frame_measurement_skew_ms": (
            None if skew_ns is None else round(skew_ns / 1e6, 3)
        ),
        "frame_state_vs_bus_max_abs": (
            None if state_diff == float("inf") else round(state_diff, 9)
        ),
        "duration_s": round((stamps[-1] - stamps[0]) / 1e9, 3) if stamps else None,
        "gripper_min_m": round(gripper_min, 6),
        "gripper_max_m": round(gripper_max, 6),
        "gripper_full_range_mm": round((gripper_max - gripper_min) * 1000.0, 3),
        "close_detected": close_index is not None,
        "close_start_s": (
            None
            if close_index is None
            else round((stamps[close_index] - stamps[0]) / 1e9, 3)
        ),
        "grasp_plateau_mm": (
            None if plateau_m is None else round(plateau_m * 1000.0, 3)
        ),
        "close_travel_mm": close_travel_mm,
        "empty_close_candidate": (
            False if plateau_m is None else plateau_m < EMPTY_CLOSE_M
        ),
        "release_after_grasp": release_after_grasp,
        "lift_proxy_joint2_rad": (
            None if lift_proxy is None else round(lift_proxy, 6)
        ),
        "object_identity": None,
        "independent_label": False,
    }


def audit_dataset(root: Path, quality: Path | None, display: str) -> dict:
    episodes = sorted((root / "episodes").glob("ep_*"))
    rows = [audit_episode(episode) for episode in episodes]

    provenance = _read_json(root / "provenance.json") if (root / "provenance.json").exists() else {}
    calibration_kinds = [entry.get("kind") for entry in provenance.get("calibration", [])]
    transformations = provenance.get("transformations", [])
    capture = provenance.get("capture", {})

    quality_summary = None
    dataset_fingerprint = None
    if quality is not None and quality.exists():
        report = _read_json(quality)
        quality_summary = report.get("summary")
        dataset_fingerprint = report.get("dataset", {}).get("root_sha256")

    return {
        "dataset_root": display,
        "dataset_fingerprint": dataset_fingerprint,
        "quality_summary": quality_summary,
        "episode_count": len(rows),
        "frames_total": sum(row["frames_lines"] for row in rows),
        "camera_names": sorted({name for row in rows for name in row["image_counts"]}),
        "calibration_kinds": calibration_kinds,
        "has_camera_calibration": any(
            kind and not str(kind).startswith(("joint_", "gripper_"))
            for kind in calibration_kinds
        ),
        "transformations": [
            {
                "operation": item.get("operation"),
                "dedup_images": item.get("params", {}).get("dedup_images"),
            }
            for item in transformations
        ],
        "capture_authorization_ref": capture.get("authorization_ref"),
        "outcomes": dict(Counter(str(row["outcome"]) for row in rows)),
        "labelled_episodes": sum(1 for row in rows if row["independent_label"]),
        "episodes_with_close": sum(1 for row in rows if row["close_detected"]),
        "episodes_with_lift_proxy": sum(
            1 for row in rows if (row["lift_proxy_joint2_rad"] or 0.0) >= LIFT_JOINT2_RAD
        ),
        "empty_close_candidates": sum(
            1 for row in rows if row["empty_close_candidate"]
        ),
        "counts_agree_all": all(row["counts_agree"] for row in rows),
        "stamps_monotonic_all": all(row["stamps_monotonic"] for row in rows),
        "measurement_stamps_monotonic_all": all(
            row["measurement_stamps_monotonic"] for row in rows
        ),
        "frame_measurement_skew_ms_max": max(
            (row["frame_measurement_skew_ms"] or 0.0 for row in rows), default=0.0
        ),
        "grasp_plateau_mm_min": min(
            (row["grasp_plateau_mm"] for row in rows if row["grasp_plateau_mm"]),
            default=0.0,
        ),
        "grasp_plateau_mm_median": round(
            statistics.median(
                [row["grasp_plateau_mm"] for row in rows if row["grasp_plateau_mm"]]
            ),
            3,
        ),
        "grasp_plateau_mm_max": max(
            (row["grasp_plateau_mm"] for row in rows if row["grasp_plateau_mm"]),
            default=0.0,
        ),
        "close_travel_mm_min": min(
            (row["close_travel_mm"] for row in rows if row["close_travel_mm"]),
            default=0.0,
        ),
        "close_travel_mm_median": round(
            statistics.median(
                [row["close_travel_mm"] for row in rows if row["close_travel_mm"]]
            ),
            3,
        ),
        "close_travel_mm_max": max(
            (row["close_travel_mm"] for row in rows if row["close_travel_mm"]),
            default=0.0,
        ),
        "episodes": rows,
    }


def scan_evidence(root: Path, max_depth: int = 3) -> list[dict]:
    """Summarise candidate trial directories without copying their content."""
    if not root.exists():
        return []
    results = []
    for directory in sorted(p for p in root.rglob("*") if p.is_dir()):
        depth = len(directory.relative_to(root).parts)
        if depth > max_depth:
            continue
        files = [p for p in directory.iterdir() if p.is_file()]
        if not files:
            continue
        suffix_counts = Counter(p.suffix.lower() for p in files)
        if suffix_counts.get(".png", 0) + suffix_counts.get(".json", 0) + suffix_counts.get(".log", 0) == 0:
            continue
        keys: set[str] = set()
        for path in files:
            if path.suffix.lower() == ".json" and path.stat().st_size <= 2_000_000:
                try:
                    keys |= _label_keys(_read_json(path))
                except (json.JSONDecodeError, OSError):
                    continue
        results.append(
            {
                "path": str(directory.relative_to(root)),
                "png": suffix_counts.get(".png", 0),
                "json": suffix_counts.get(".json", 0),
                "log": suffix_counts.get(".log", 0),
                "md": suffix_counts.get(".md", 0),
                "label_keys": sorted(keys),
                "has_readme": any(path.name.lower() == "readme.md" for path in files),
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--quality", type=Path, default=None)
    parser.add_argument("--evidence", action="append", type=Path, default=[])
    parser.add_argument(
        "--redact-prefix",
        action="append",
        default=[],
        metavar="LABEL=PATH",
        help="replace a local path prefix in the report; repeatable",
    )
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    if not (args.dataset / "episodes").is_dir():
        parser.error(f"not a native dataset root: {args.dataset}")

    prefixes: list[tuple[str, str]] = [("<home>", str(Path.home()))]
    for item in args.redact_prefix:
        label, _, value = item.partition("=")
        if not label or not value:
            parser.error(f"--redact-prefix expects LABEL=PATH, got {item!r}")
        prefixes.append((label, value))

    report = {
        "schema": "jcheng.pcp_retention_data_audit.v1",
        "read_only": True,
        "dataset": audit_dataset(
            args.dataset,
            args.quality,
            _display(args.dataset, prefixes),
        ),
        "evidence": {
            _display(root, prefixes): scan_evidence(root) for root in args.evidence
        },
    }

    text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")

    dataset = report["dataset"]
    print(
        "episodes={episode_count} frames={frames_total} labelled={labelled_episodes} "
        "outcomes={outcomes} close={episodes_with_close} lift_proxy={episodes_with_lift_proxy} "
        "empty_close={empty_close_candidates} counts_agree={counts_agree_all} "
        "monotonic={stamps_monotonic_all} skew_ms_max={frame_measurement_skew_ms_max} "
        "camera_cal={has_camera_calibration}".format(**dataset)
    )
    print(
        "grasp_plateau_mm min/median/max [{grasp_plateau_mm_min}, "
        "{grasp_plateau_mm_median}, {grasp_plateau_mm_max}]; close_travel_mm "
        "[{close_travel_mm_min}, {close_travel_mm_median}, {close_travel_mm_max}]".format(
            **dataset
        )
    )
    for root, rows in report["evidence"].items():
        print(f"evidence {root}: {len(rows)} candidate directories")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
