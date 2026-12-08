#!/usr/bin/env python3
"""Build the MVE-2 mixed denominator fixture.

This is a **contract test**, not a physical trial. It produces
`data/mve2_mixed_fixture.jsonl` with:

* real-like valid records (one duplicate episode_id, two distinct IDs);
* one constructed record;
* one traceable cross-domain fixture;
* real-like counterexamples: missing side calibration, missing per-frame depth
  sequence, sequence/frame mismatch, non-finite depth value, cross-domain with
  no conversion.

Run from the experiment directory:
    python3 tools/build_mve2_mixed_fixture.py
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

DATE = "2026-12-08"


def base() -> dict:
    return {
        "episode_id": "mixed-real-seated-a",
        "session_id": "mve2-mixed-20261208",
        "attempt_id": "mixed-001",
        "source": "pre_collection",
        "trial_class": "real",
        "time_source": "sensor_capture",
        "clock_domain": "utc",
        "t_release": f"{DATE}T12:00:00.000Z",
        "command_outcome": "COMPLETED",
        "gripper_width_m": 0.0995,
        "target": {
            "frame": "cell",
            "pose": [0.2135, -0.0032, 0.0048],
            "yaw_deg": 1.18,
            "calibration_id": "cell_piper_x_20261130",
        },
        "tray": {"dimensions_m": [0.128, 0.086, 0.044], "mass_kg": 0.069},
        "views": {
            "side_depth": {
                "source": "d435i_side_fixture",
                "calibration_id": "side_ref_fixture",
                "clock_domain": "utc",
                "time_source": "sensor_capture",
                "frames": [
                    {"t": f"{DATE}T12:00:00.100Z", "path": "fixture/side_1.png"},
                    {"t": f"{DATE}T12:00:00.200Z", "path": "fixture/side_2.png"},
                    {"t": f"{DATE}T12:00:00.300Z", "path": "fixture/side_3.png"},
                    {"t": f"{DATE}T12:00:00.400Z", "path": "fixture/side_4.png"},
                ],
            },
            "top": {
                "source": "gemini_top_fixture",
                "calibration_id": "top_fixture",
                "clock_domain": "utc",
                "time_source": "sensor_capture",
                "frames": [
                    {"t": f"{DATE}T12:00:00.400Z", "path": "fixture/top_1.png"}
                ],
                "association": "inside_target",
            },
            "independent": {
                "source": "aux_view_fixture",
                "calibration_id": "aux_fixture",
                "clock_domain": "utc",
                "time_source": "sensor_capture",
                "role": "ground_truth_only",
                "frames": [
                    {"t": f"{DATE}T12:00:00.400Z", "path": "fixture/aux_1.png"}
                ],
            },
        },
        "candidate_features": {
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "bottom_sigma_mm": 0.05,
            "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "object_target_association": "inside_target",
            "timestamp_class": "captured",
        },
        "ground_truth": {
            "label": "seated",
            "source": "independent_view_fixture",
            "confidence": "high",
            "independence": "independent",
            "reviewer": "mixed fixture",
            "reviewed_at": DATE,
            "note": "MVE-2 denominator fixture; not a physical trial.",
        },
        "note": "MVE-2 denominator fixture; not a physical trial.",
    }


def with_ids(record: dict, episode_id: str, attempt_id: str) -> dict:
    record = copy.deepcopy(record)
    record["episode_id"] = episode_id
    record["attempt_id"] = attempt_id
    return record


def main() -> int:
    records = []
    original = with_ids(base(), "mixed-real-seated-a", "mixed-001")
    records.append(original)

    duplicate = with_ids(base(), "mixed-real-seated-a", "mixed-002")
    duplicate["candidate_features"]["bottom_mm"] = 4.45
    duplicate["candidate_features"]["bottom_values_mm"] = [4.44, 4.45, 4.45, 4.44]
    duplicate["note"] = "Duplicate episode_id for the conflict audit; not a physical trial."
    records.append(duplicate)

    records.append(with_ids(base(), "mixed-real-seated-b", "mixed-003"))

    rebound = with_ids(base(), "mixed-real-rebound", "mixed-004")
    rebound["candidate_features"]["bottom_values_mm"] = [4.46, 4.46, 6.80, 6.80]
    rebound["candidate_features"]["bottom_sigma_mm"] = 1.2
    rebound["ground_truth"]["label"] = "rebound"
    rebound["note"] = "Rebound fixture; not a physical trial."
    records.append(rebound)

    constructed = with_ids(base(), "mixed-constructed-stable", "mixed-005")
    constructed["source"] = "constructed"
    constructed["trial_class"] = "constructed"
    constructed["ground_truth"]["independence"] = "constructed"
    constructed["ground_truth"]["source"] = "constructed_state_logic"
    constructed["note"] = "Constructed state; not a physical trial."
    records.append(constructed)

    missing_calibration = with_ids(
        base(), "mixed-missing-side-calibration", "mixed-006"
    )
    missing_calibration["views"]["side_depth"].pop("calibration_id")
    missing_calibration["note"] = "Missing side-depth calibration; not a physical trial."
    records.append(missing_calibration)

    missing_depth = with_ids(
        base(), "mixed-missing-depth-sequence", "mixed-007"
    )
    missing_depth["candidate_features"].pop("bottom_values_mm")
    missing_depth["note"] = "Missing per-frame depth sequence; not a physical trial."
    records.append(missing_depth)

    mismatch = with_ids(
        base(), "mixed-depth-sequence-mismatch", "mixed-008"
    )
    mismatch["candidate_features"]["bottom_values_mm"] = [4.45, 4.46, 4.46]
    mismatch["note"] = "Depth sequence/frame mismatch; not a physical trial."
    records.append(mismatch)

    nonfinite = with_ids(
        base(), "mixed-depth-sequence-nonfinite", "mixed-009"
    )
    nonfinite["candidate_features"]["bottom_values_mm"] = [
        4.45,
        "NaN",
        4.46,
        4.45,
    ]
    nonfinite["note"] = "Non-finite depth sequence; not a physical trial."
    records.append(nonfinite)

    no_conversion = with_ids(
        base(), "mixed-cross-domain-no-conversion", "mixed-010"
    )
    no_conversion["views"]["side_depth"]["clock_domain"] = "side_clock"
    no_conversion["note"] = "Cross-domain without conversion; not a physical trial."
    records.append(no_conversion)

    converted = with_ids(
        base(), "mixed-cross-domain-with-conversion", "mixed-011"
    )
    converted["source"] = "fixture"
    converted["trial_class"] = "fixture"
    converted["ground_truth"]["independence"] = "fixture"
    converted["ground_truth"]["source"] = "contract_fixture"
    converted["views"]["side_depth"]["clock_domain"] = "side_clock"
    converted["views"]["side_depth"]["time_conversion"] = {
        "from_domain": "side_clock",
        "to_domain": "utc",
        "offset_ms": 1000.0,
        "method": "session_log_offset",
        "evidence": "mixed fixture: side clock = UTC - 1000 ms",
    }
    for frame in converted["views"]["side_depth"]["frames"]:
        frame["t"] = frame["t"].replace("12:00:00", "11:59:59")
    converted["note"] = (
        "Traceable cross-domain conversion fixture; not a physical trial."
    )
    records.append(converted)

    out = Path(__file__).resolve().parents[1] / "data" / "mve2_mixed_fixture.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"wrote {len(records)} mixed fixture records to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
