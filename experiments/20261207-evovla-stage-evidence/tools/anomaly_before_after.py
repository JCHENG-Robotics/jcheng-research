#!/usr/bin/env python3
"""Before/after verdicts for the three invalid-input paths.

The "before" side loads the v1 snapshot (`replay_v1_snapshot.py`, commit
1cfd999); the "after" side loads the updated replay harness (`replay.py`). The
cases are hand-built from one valid seated measurement so the only difference
is the invalid input. No manifest, image or device is read.

Usage:
    python3 tools/anomaly_before_after.py \
        --out-json data/anomaly_before_after.json \
        --out-markdown data/anomaly_before_after.md
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE: dict[str, Any] = {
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
    "ground_truth": {"label": "success", "independence": "independent"},
}


def changed(**changes: Any) -> dict[str, Any]:
    measurement = {**BASE["b_measurement"], **changes}
    return {**BASE, "b_measurement": measurement}


def without_dy() -> dict[str, Any]:
    measurement = {
        key: value
        for key, value in BASE["b_measurement"].items()
        if key != "dy_mm"
    }
    return {**BASE, "b_measurement": measurement}


CASES: list[tuple[str, str, dict[str, Any]]] = [
    ("valid_seated", "valid seated control", BASE),
    (
        "valid_lateral",
        "valid lateral over-threshold control",
        changed(
            dy_mm=-7.0,
            bottom_mm=4.38,
            bottom_values_mm=[4.37, 4.40, 4.36, 4.37],
            bottom_sigma_mm=0.22,
        ),
    ),
    ("missing_dy", "depth mode missing dy_mm", without_dy()),
    ("nan_dy", "dy_mm = NaN", changed(dy_mm=float("nan"))),
    ("negative_window", "window_span_ms = -1", changed(window_span_ms=-1)),
    (
        "negative_window_with_lateral",
        "negative window plus a valid lateral failure",
        changed(
            dy_mm=-7.0,
            window_span_ms=-1,
            bottom_mm=4.38,
            bottom_values_mm=[4.37, 4.40, 4.36, 4.37],
            bottom_sigma_mm=0.22,
        ),
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-json",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "anomaly_before_after.json",
    )
    parser.add_argument(
        "--out-markdown",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "anomaly_before_after.md",
    )
    args = parser.parse_args()

    here = Path(__file__).resolve()
    experiment = here.parents[1]
    v1 = load_module("mve1_replay_v1", experiment / "tools" / "replay_v1_snapshot.py")
    v2 = load_module("mve1_replay_v2", experiment / "replay.py")

    rows = []
    for case_id, description, case in CASES:
        before_label, before_reason = v1.classify_c(case)
        after_label, after_reason = v2.classify_temporal(case)
        rows.append(
            {
                "case_id": case_id,
                "description": description,
                "before": {"label": before_label, "reason": before_reason},
                "after": {"label": after_label, "reason": after_reason},
                "changed": before_label != after_label
                or before_reason != after_reason,
            }
        )

    payload = {
        "before_harness": "tools/replay_v1_snapshot.py (commit 1cfd999)",
        "after_harness": "replay.py (follow-up)",
        "cases": rows,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")

    lines = [
        "# Invalid-input before/after",
        "",
        "| Case | Input | v1 (before) | v2 (after) | v2 reason |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['case_id']}` | {row['description']} | "
            f"{row['before']['label']} ({row['before']['reason']}) | "
            f"{row['after']['label']} | {row['after']['reason']} |"
        )
    args.out_markdown.parent.mkdir(parents=True, exist_ok=True)
    args.out_markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
