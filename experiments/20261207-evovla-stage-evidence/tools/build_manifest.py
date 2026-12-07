#!/usr/bin/env python3
"""Build the frozen MVE-1 manifests from the historical evidence tree.

Read-only. The committed JSONL files are the frozen set; this script exists so
the values and hashes can be regenerated and audited. It never reads an image
for a verdict and never writes into the evidence repositories.

Usage:
    python3 tools/build_manifest.py --root /path/to/jcheng-robotics
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

# Source files used by the frozen episodes. Paths are relative to the
# workspace root. `jcheng-system` is the canonical checkout; the DTC files are
# in the 2026-12-07 calibration worktree because that is where the run wrote
# them.
SOURCES = {
    "g0r1_attempts": "research_audit/G0-R1/01_ATTEMPT_REGISTER.jsonl",
    "g0r1_ground_truth": "research_audit/G0-R1/03_GROUND_TRUTH_AUDIT.md",
    "g0r1_feasibility": "research_audit/G0-R1/05_DATASET_FEASIBILITY.md",
    "system_1201_pick_place_readme": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_pick_place/README.md"
    ),
    "system_1201_after_place": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_pick_place/after_place.png"
    ),
    "system_1201_after_place_overlay": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_pick_place/"
        "after_place_overlay.png"
    ),
    "system_1201_tray_retry_readme": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/"
        "README.md"
    ),
    "system_1201_session_place": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/"
        "session_place.json"
    ),
    "system_1201_session_place2": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/"
        "session_place2.json"
    ),
    "system_1201_at_release": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/"
        "tray_at_release_crop_1201.png"
    ),
    "system_1201_after_place1": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/"
        "tray_after_place1_crop_1201.png"
    ),
    "system_1201_after_place2": (
        "jcheng-system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/"
        "tray_after_place2_crop_1201.png"
    ),
    "softseat_1204_readme": (
        "servo_session/wrist_capture_20261203/evidence_20261204_insert_softseat/"
        "README.md"
    ),
    "softseat_1204_run3": (
        "servo_session/wrist_capture_20261203/evidence_20261204_insert_softseat/"
        "run3_report.json"
    ),
    "softseat_1204_top_final": (
        "servo_session/wrist_capture_20261203/evidence_20261204_insert_softseat/"
        "top_final_zoom.png"
    ),
    "place_1206_run1_log": "servo_session/runs_20261206/place_side/place_run1.log",
    "place_1206_run2_log": "servo_session/runs_20261206/place_side/place_run2.log",
    "place_1206_run3_log": "servo_session/runs_20261206/place_side/place_run3.log",
    "place_1206_run3_result": "servo_session/runs_20261206/place_side/place_result.json",
    "place_1206_run4_log": "servo_session/runs_20261206/place_side/place_run4.log",
    "place_1206_run4_result": (
        "servo_session/runs_20261206/place_side/place_result_run4.json"
    ),
    "place_1206_post_top": "servo_session/runs_20261206/place_side/post_top.png",
    "side_1205_ref": "servo_session/runs_20261205/side_ref.json",
    "side_1205_seated": "servo_session/runs_20261205/side.png",
    "side_1205_seated_cal": "servo_session/runs_20261205/side_seated.png",
    "side_1205_rim44": "servo_session/runs_20261205/sideA.png",
    "side_1205_rim24": "servo_session/runs_20261205/sideB.png",
    "side_1205_empty": "servo_session/runs_20261205/side_empty.png",
    "dtc_center": (
        ".worktrees/dtc-calibration/evidence/20261207_dtc/slot_drop_center.json"
    ),
    "dtc_offset2mm": (
        ".worktrees/dtc-calibration/evidence/20261207_dtc/slot_drop_offset2mm.json"
    ),
    "dtc_demo_chain": (
        ".worktrees/dtc-calibration/evidence/20261207_dtc/demo_chain.json"
    ),
    "skills_verify_insertion": "jcheng-skills/skills/verification/verify_insertion.yaml",
    "skills_verify_retention": "jcheng-skills/skills/verification/verify_retention.yaml",
    "skills_traditional": "jcheng-skills/src/jcheng_skills/traditional.py",
    "system_mainline_status": "jcheng-system/docs/PIPER-MAINLINE-STATUS.md",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def depth_measurement(
    *,
    measured_mm: float,
    expected_mm: float,
    tolerance_m: float,
    bottom_mm: float,
    dy_mm: float,
    dx_mm: float,
    width_mm: float,
    frames: int,
    span_ms: int,
    bottom_values: list[float],
    sigma_mm: float,
    timestamp: str,
    timestamp_class: str,
    timestamp_source: str,
    source: str,
) -> dict:
    bottom_range = round(max(bottom_values) - min(bottom_values), 3)
    return {
        "kind": "depth",
        "measured_depth_m": round(measured_mm / 1000.0, 6),
        "expected_depth_m": round(expected_mm / 1000.0, 6),
        "tolerance_m": tolerance_m,
        "bottom_mm": bottom_mm,
        "dy_mm": dy_mm,
        "dx_mm": dx_mm,
        "width_mm": width_mm,
        "frames": frames,
        "window_span_ms": span_ms,
        "bottom_values_mm": bottom_values,
        "bottom_range_mm": bottom_range,
        "bottom_sigma_mm": sigma_mm,
        "object_present": True,
        "target_visible": True,
        "scene_shift": False,
        "mask_fragmented": False,
        "after_release": True,
        "timestamp": timestamp,
        "timestamp_class": timestamp_class,
        "timestamp_source": timestamp_source,
        "source": source,
    }


def after_observation(
    *,
    kind: str,
    path: str,
    source_valid: bool,
    target_visible: bool,
    object_visible: bool,
    association: str,
    timestamp: str | None,
    timestamp_class: str,
    timestamp_source: str,
    note: str,
) -> dict:
    return {
        "present": True,
        "kind": kind,
        "path": path,
        "source_valid": source_valid,
        "target_visible": target_visible,
        "object_visible": object_visible,
        "association": association,
        "after_release": True,
        "timestamp": timestamp,
        "timestamp_class": timestamp_class,
        "timestamp_source": timestamp_source,
        "note": note,
    }


EPISODES = [
    {
        "episode_id": "20261201-P01",
        "group": "20261201_pick_place",
        "attempt_id": "A-20261201-P01",
        "session_id": "20261201_pick_place",
        "stage": "place",
        "assessable": True,
        "command_outcome": "COMPLETED",
        "command_source": "system_1201_pick_place_readme",
        "ground_truth": {
            "label": "unknown",
            "source": "G0-R1 03_GROUND_TRUTH_AUDIT A-20261201-P01; MVE-0B 05",
            "confidence": "low",
            "independence": "none",
            "note": (
                "Author says PASS; the overlay shows the tray and the projected "
                "rectangle separated; MVE-0B found H1/H2 non-identifiable."
            ),
        },
        "b_measurement": None,
        "after_release": after_observation(
            kind="model_overlay",
            path=SOURCES["system_1201_after_place_overlay"],
            source_valid=False,
            target_visible=True,
            object_visible=True,
            association="ambiguous",
            timestamp=None,
            timestamp_class="absent",
            timestamp_source="no generator or capture timestamp",
            note=(
                "Model-to-model overlay; G0-R1/MVE-0B reject it as an "
                "independent seating measurement."
            ),
        ),
        "observations": [
            SOURCES["system_1201_after_place"],
            SOURCES["system_1201_after_place_overlay"],
        ],
        "latency_ms": None,
        "latency_source": "not recorded",
        "notes": "One episode; the lift and place commands completed.",
    },
    {
        "episode_id": "20261201-P02",
        "group": "20261201_tray_retry",
        "attempt_id": "A-20261201-P02",
        "session_id": "20261201_tray_retry",
        "stage": "pick",
        "assessable": False,
        "command_outcome": "UNKNOWN",
        "command_source": "G0-R1 01_ATTEMPT_REGISTER",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 A-20261201-P02",
            "confidence": "high",
            "independence": "operator",
            "note": "Pick failure; no place occurred.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "Pick-only failure; not in the place denominator.",
    },
    {
        "episode_id": "20261201-P03",
        "group": "20261201_tray_retry",
        "attempt_id": "A-20261201-P03",
        "session_id": "20261201_tray_retry",
        "stage": "place",
        "assessable": True,
        "command_outcome": "COMPLETED",
        "command_source": "system_1201_session_place",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 03 A-20261201-P03; tray retry README step 8",
            "confidence": "high",
            "independence": "operator",
            "note": "Tray slid out after release; on the table in front of the frame.",
        },
        "b_measurement": None,
        "after_release": after_observation(
            kind="top_crop",
            path=SOURCES["system_1201_after_place1"],
            source_valid=True,
            target_visible=True,
            object_visible=True,
            association="outside_target",
            timestamp="2026-12-01T10:40:28.656230+00:00",
            timestamp_class="derived",
            timestamp_source="session_place.json finished_at",
            note=(
                "Top crop after the run: the tray is outside the black frame; "
                "the operator confirmed the same in the README."
            ),
        ),
        "observations": [
            SOURCES["system_1201_at_release"],
            SOURCES["system_1201_after_place1"],
        ],
        "latency_ms": None,
        "latency_source": "after-run crop; release-to-capture not recorded",
        "notes": "Place 1: all place steps COMPLETED; tray slid out.",
    },
    {
        "episode_id": "20261201-P04",
        "group": "20261201_tray_retry",
        "attempt_id": "A-20261201-P04",
        "session_id": "20261201_tray_retry",
        "stage": "place",
        "assessable": True,
        "command_outcome": "COMPLETED",
        "command_source": "system_1201_session_place2",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 03 A-20261201-P04; tray retry README step 12",
            "confidence": "high",
            "independence": "operator",
            "note": "Operator confirms the tray did not go in and is not aligned.",
        },
        "b_measurement": None,
        "after_release": after_observation(
            kind="top_crop",
            path=SOURCES["system_1201_after_place2"],
            source_valid=True,
            target_visible=True,
            object_visible=True,
            association="outside_target",
            timestamp="2026-12-01T10:56:13.446224+00:00",
            timestamp_class="derived",
            timestamp_source="session_place2.json finished_at",
            note=(
                "Top crop after place 2: the tray is outside the black frame; "
                "the operator confirms not seated."
            ),
        ),
        "observations": [
            SOURCES["system_1201_at_release"],
            SOURCES["system_1201_after_place2"],
        ],
        "latency_ms": None,
        "latency_source": "after-run crop; release-to-capture not recorded",
        "notes": "Place 2: all place steps COMPLETED; tray not seated.",
    },
    {
        "episode_id": "20261201-P05",
        "group": "20261201_close_lift",
        "attempt_id": "A-20261201-P05",
        "session_id": "20261201_close_lift_gate",
        "stage": "pick",
        "assessable": False,
        "command_outcome": "UNKNOWN",
        "command_source": "G0-R1 01_ATTEMPT_REGISTER",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 A-20261201-P05",
            "confidence": "medium",
            "independence": "operator",
            "note": "Close 54.1 mm on the rim; lift UNKNOWN; no place.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "Pick/lift failure; not in the place denominator.",
    },
    {
        "episode_id": "20261204-P01",
        "group": "20261204_insert_softseat",
        "attempt_id": "A-20261204-P01",
        "session_id": "20261204_insert_softseat",
        "stage": "place",
        "assessable": True,
        "command_outcome": "COMPLETED",
        "command_source": "softseat_1204_run3",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 rev 2: researcher confirmation 2026-12-07",
            "confidence": "high",
            "independence": "researcher",
            "note": (
                "Tray did not land in the frame; no side-view post. README "
                "success claim rejected; PR_PLAN 10 cm+ miss."
            ),
        },
        "b_measurement": None,
        "after_release": after_observation(
            kind="top_crop",
            path=SOURCES["softseat_1204_top_final"],
            source_valid=False,
            target_visible=True,
            object_visible=True,
            association="ambiguous",
            timestamp="2026-12-04T02:54:56.943396+00:00",
            timestamp_class="derived",
            timestamp_source="run3_report.json finished_at",
            note=(
                "Top view only; seated and on-rim differ by ~2 px and the "
                "feature ambiguity is 10-12 px (MVE-0B). Not a seating verdict."
            ),
        ),
        "observations": [
            SOURCES["softseat_1204_top_final"],
        ],
        "latency_ms": 7340.0,
        "latency_source": "run3_report.json retreat motion_s",
        "notes": "Soft-seat 4/4 COMPLETED; no contact retreat; tray not seated.",
    },
    {
        "episode_id": "20261206-P01",
        "group": "20261206_place_side",
        "attempt_id": "A-20261206-P01",
        "session_id": "20261206_place_side",
        "stage": "place",
        "assessable": False,
        "command_outcome": "REFUSED",
        "command_source": "place_1206_run1_log",
        "ground_truth": {
            "label": "unassessable",
            "source": "G0-R1 A-20261206-P01",
            "confidence": "high",
            "independence": "operator",
            "note": "Refused before insert: side view does not look like the held tray.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "No physical insert; no task outcome.",
    },
    {
        "episode_id": "20261206-P02",
        "group": "20261206_place_side",
        "attempt_id": "A-20261206-P02",
        "session_id": "20261206_place_side",
        "stage": "place",
        "assessable": False,
        "command_outcome": "REFUSED",
        "command_source": "place_1206_run2_log",
        "ground_truth": {
            "label": "unassessable",
            "source": "G0-R1 A-20261206-P02",
            "confidence": "high",
            "independence": "operator",
            "note": "Refused before insert: tray mask 0 px.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "No physical insert; no task outcome.",
    },
    {
        "episode_id": "20261206-P03",
        "group": "20261206_place_side",
        "attempt_id": "A-20261206-P03",
        "session_id": "20261206_place_side",
        "stage": "place",
        "assessable": True,
        "command_outcome": "COMPLETED",
        "command_source": "place_1206_run3_log",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 A-20261206-P03; place_result.json; post_top.png",
            "confidence": "medium",
            "independence": "convergent",
            "note": (
                "Side dy -7.0 mm, bottom 4.38 vs ref 4.46, seated=false; "
                "post_top is consistent with a small offset. The side "
                "measurement is also B's input, so the label is convergent, "
                "not independent."
            ),
        },
        "b_measurement": depth_measurement(
            measured_mm=4.38,
            expected_mm=4.46,
            tolerance_m=0.002,
            bottom_mm=4.38,
            dy_mm=-7.0,
            dx_mm=-0.48,
            width_mm=116.72,
            frames=4,
            span_ms=133,
            bottom_values=[4.37, 4.40, 4.36, 4.37],
            sigma_mm=0.22,
            timestamp="2026-12-06T16:52:00+08:00",
            timestamp_class="derived",
            timestamp_source="place_result.json file write time / session log",
            source=SOURCES["place_1206_run3_result"],
        ),
        "after_release": after_observation(
            kind="top_crop",
            path=SOURCES["place_1206_post_top"],
            source_valid=False,
            target_visible=True,
            object_visible=True,
            association="ambiguous",
            timestamp="2026-12-06T16:52:00+08:00",
            timestamp_class="derived",
            timestamp_source="place_result.json file write time",
            note=(
                "Top view after retreat; consistent with a small offset but "
                "not a seating measurement on its own."
            ),
        ),
        "observations": [
            SOURCES["place_1206_run3_log"],
            SOURCES["place_1206_run3_result"],
            SOURCES["place_1206_post_top"],
        ],
        "latency_ms": 6150.0,
        "latency_source": "place_run3.log retreat motion_s + 133 ms window",
        "notes": "Insert reached z without contact; side view says not seated.",
    },
    {
        "episode_id": "20261206-P04",
        "group": "20261206_place_side",
        "attempt_id": "A-20261206-P04",
        "session_id": "20261206_place_side",
        "stage": "place",
        "assessable": True,
        "command_outcome": "COMPLETED",
        "command_source": "place_1206_run4_log",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 A-20261206-P04; place_result_run4.json; post_top.png",
            "confidence": "medium",
            "independence": "convergent",
            "note": (
                "Side dy -6.0 mm, bottom 4.36 vs ref 4.46, seated=false; "
                "post_top is consistent. The side measurement is also B's "
                "input, so the label is convergent, not independent."
            ),
        },
        "b_measurement": depth_measurement(
            measured_mm=4.36,
            expected_mm=4.46,
            tolerance_m=0.002,
            bottom_mm=4.36,
            dy_mm=-6.0,
            dx_mm=0.04,
            width_mm=116.40,
            frames=4,
            span_ms=133,
            bottom_values=[4.26, 4.38, 4.42, 4.39],
            sigma_mm=0.24,
            timestamp="2026-12-06T17:00:00+08:00",
            timestamp_class="derived",
            timestamp_source="place_result_run4.json file write time / session log",
            source=SOURCES["place_1206_run4_result"],
        ),
        "after_release": after_observation(
            kind="top_crop",
            path=SOURCES["place_1206_post_top"],
            source_valid=False,
            target_visible=True,
            object_visible=True,
            association="ambiguous",
            timestamp="2026-12-06T17:00:00+08:00",
            timestamp_class="derived",
            timestamp_source="place_result_run4.json file write time",
            note=(
                "Top view after retreat; consistent with a small offset but "
                "not a seating measurement on its own."
            ),
        ),
        "observations": [
            SOURCES["place_1206_run4_log"],
            SOURCES["place_1206_run4_result"],
            SOURCES["place_1206_post_top"],
        ],
        "latency_ms": 7040.0,
        "latency_source": "place_run4.log retreat motion_s + 133 ms window",
        "notes": "Insert reached z without contact; side view says not seated.",
    },
    {
        "episode_id": "20261206-P05",
        "group": "20261206_full_run8",
        "attempt_id": "A-20261206-P05",
        "session_id": "20261206_full_run8",
        "stage": "pick",
        "assessable": False,
        "command_outcome": "UNKNOWN",
        "command_source": "G0-R1 01_ATTEMPT_REGISTER",
        "ground_truth": {
            "label": "failure",
            "source": "G0-R1 A-20261206-P05",
            "confidence": "high",
            "independence": "operator",
            "note": "Descend deviation 2.14 deg > 0.8 deg; no close/grasp.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "Pick failure; not in the place denominator.",
    },
    {
        "episode_id": "20261206-P06",
        "group": "20261206_full_run12",
        "attempt_id": "A-20261206-P06",
        "session_id": "20261206_full_run12",
        "stage": "place",
        "assessable": False,
        "command_outcome": "PARTIAL",
        "command_source": "G0-R1 01_ATTEMPT_REGISTER",
        "ground_truth": {
            "label": "unknown",
            "source": "G0-R1 A-20261206-P06",
            "confidence": "low",
            "independence": "none",
            "note": "Place-only correction sequence; no final post verdict.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "Partial place sequence; no final outcome; not assessable.",
    },
    {
        "episode_id": "20261206-P07",
        "group": "20261206_pick_fixture",
        "attempt_id": "A-20261206-P07",
        "session_id": "20261206_pick_fixture",
        "stage": "pick",
        "assessable": False,
        "command_outcome": "COMPLETED",
        "command_source": "G0-R1 01_ATTEMPT_REGISTER",
        "ground_truth": {
            "label": "unassessable",
            "source": "G0-R1 A-20261206-P07",
            "confidence": "medium",
            "independence": "operator",
            "note": "Pick fixture only; no place.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "Pick only; not a task outcome.",
    },
    {
        "episode_id": "20261206-P08",
        "group": "20261206_recover_pick",
        "attempt_id": "A-20261206-P08",
        "session_id": "20261206_recover_pick",
        "stage": "pick",
        "assessable": False,
        "command_outcome": "COMPLETED",
        "command_source": "G0-R1 01_ATTEMPT_REGISTER",
        "ground_truth": {
            "label": "unassessable",
            "source": "G0-R1 A-20261206-P08",
            "confidence": "medium",
            "independence": "operator",
            "note": "Recover pick only; no place.",
        },
        "b_measurement": None,
        "after_release": None,
        "observations": [],
        "latency_ms": None,
        "latency_source": "not applicable",
        "notes": "Pick only; not a task outcome.",
    },
]


CONSTRUCTED = [
    {
        "case_id": "constructed-side-seated-single",
        "evidence_class": "constructed",
        "source": "2026-12-05 side_ref.json (one seated frame)",
        "expected_state": "seated",
        "b_measurement": {
            "kind": "side_contour",
            "contour_drop_px": 68.0,
            "seated_min_drop_px": 54.0,
            "empty_max_drop_px": 15.0,
            "frames": 1,
            "window_span_ms": 0,
            "timestamp_class": "derived",
            "after_release": True,
            "object_present": True,
            "target_visible": True,
            "width_mm": 128.0,
            "source": SOURCES["side_1205_ref"],
        },
        "after_release": None,
        "notes": "One frame only; strict C must abstain (no short window).",
    },
    {
        "case_id": "constructed-side-seated-window",
        "evidence_class": "constructed",
        "source": "2026-12-05 side.png + side_seated.png (two seated frames, 26 min apart)",
        "expected_state": "seated",
        "b_measurement": {
            "kind": "side_contour",
            "contour_drop_px": 68.0,
            "seated_min_drop_px": 54.0,
            "empty_max_drop_px": 15.0,
            "frames": 2,
            "window_span_ms": 100,
            "timestamp_class": "derived",
            "after_release": True,
            "object_present": True,
            "target_visible": True,
            "width_mm": 128.0,
            "source": SOURCES["side_1205_ref"],
        },
        "after_release": None,
        "notes": (
            "The two real captures are 26 min apart; the 100 ms span is a "
            "synthetic short-window copy for state-logic testing only."
        ),
    },
    {
        "case_id": "constructed-side-rim44",
        "evidence_class": "constructed",
        "source": "2026-12-05 sideA.png",
        "expected_state": "rim_blocked",
        "b_measurement": {
            "kind": "side_contour",
            "contour_drop_px": 44.0,
            "seated_min_drop_px": 54.0,
            "empty_max_drop_px": 15.0,
            "frames": 2,
            "window_span_ms": 100,
            "timestamp_class": "derived",
            "after_release": True,
            "object_present": True,
            "target_visible": True,
            "width_mm": 128.0,
            "source": SOURCES["side_1205_rim44"],
        },
        "after_release": None,
        "notes": "One camera session; not an independent physical episode.",
    },
    {
        "case_id": "constructed-side-rim24",
        "evidence_class": "constructed",
        "source": "2026-12-05 sideB.png",
        "expected_state": "rim_blocked",
        "b_measurement": {
            "kind": "side_contour",
            "contour_drop_px": 24.0,
            "seated_min_drop_px": 54.0,
            "empty_max_drop_px": 15.0,
            "frames": 2,
            "window_span_ms": 100,
            "timestamp_class": "derived",
            "after_release": True,
            "object_present": True,
            "target_visible": True,
            "width_mm": 128.0,
            "source": SOURCES["side_1205_rim24"],
        },
        "after_release": None,
        "notes": "One camera session; not an independent physical episode.",
    },
    {
        "case_id": "constructed-side-empty",
        "evidence_class": "constructed",
        "source": "2026-12-05 side_empty.png",
        "expected_state": "empty",
        "b_measurement": {
            "kind": "side_contour",
            "contour_drop_px": 0.0,
            "seated_min_drop_px": 54.0,
            "empty_max_drop_px": 15.0,
            "frames": 2,
            "window_span_ms": 100,
            "timestamp_class": "derived",
            "after_release": True,
            "object_present": False,
            "target_visible": True,
            "width_mm": 0.0,
            "source": SOURCES["side_1205_empty"],
        },
        "after_release": None,
        "notes": "Empty-slot reference; not an independent physical episode.",
    },
    {
        "case_id": "sim-slot-center",
        "evidence_class": "simulated",
        "source": "DTC 2026-12-07 slot_drop_center.json (domain 43)",
        "expected_state": "seated",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.004229,
            "expected_depth_m": 0.004229,
            "tolerance_m": 0.002,
            "bottom_mm": 4.229,
            "dy_mm": 0.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "frames": 2,
            "window_span_ms": 100,
            "bottom_values_mm": [4.229, 4.229],
            "bottom_range_mm": 0.0,
            "bottom_sigma_mm": 0.0,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp": "2026-12-07T19:17:11+08:00",
            "timestamp_class": "captured",
            "timestamp_source": "slot_drop_center.json started_at",
            "source": SOURCES["dtc_center"],
        },
        "after_release": None,
        "notes": "Simulation; not a physical positive.",
    },
    {
        "case_id": "sim-slot-offset2mm",
        "evidence_class": "simulated",
        "source": "DTC 2026-12-07 slot_drop_offset2mm.json (domain 43)",
        "expected_state": "rim_blocked",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.006715,
            "expected_depth_m": 0.004229,
            "tolerance_m": 0.002,
            "bottom_mm": 6.715,
            "dy_mm": 2.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "frames": 2,
            "window_span_ms": 100,
            "bottom_values_mm": [6.715, 6.715],
            "bottom_range_mm": 0.0,
            "bottom_sigma_mm": 0.0,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp": "2026-12-07T19:17:24+08:00",
            "timestamp_class": "captured",
            "timestamp_source": "slot_drop_offset2mm.json started_at",
            "source": SOURCES["dtc_offset2mm"],
        },
        "after_release": None,
        "notes": "Simulation; the offset is blocked by the rim.",
    },
    {
        "case_id": "sim-demo-chain",
        "evidence_class": "simulated",
        "source": "DTC 2026-12-07 demo_chain.json (domain 43)",
        "expected_state": "not_seated",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.006058,
            "expected_depth_m": 0.004229,
            "tolerance_m": 0.002,
            "bottom_mm": 6.058,
            "dy_mm": 101.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "frames": 2,
            "window_span_ms": 100,
            "bottom_values_mm": [6.058, 6.058],
            "bottom_range_mm": 0.0,
            "bottom_sigma_mm": 0.0,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp": "2026-12-07T19:49:00+08:00",
            "timestamp_class": "derived",
            "timestamp_source": "demo_chain.json file write time",
            "source": SOURCES["dtc_demo_chain"],
        },
        "after_release": None,
        "notes": "Synthetic IK chain; 101 mm off in y, -2.30 rad yaw.",
    },
    {
        "case_id": "synthetic-seated-stable",
        "evidence_class": "synthetic",
        "source": "synthetic state-logic sequence",
        "expected_state": "seated",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.00446,
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "frames": 4,
            "window_span_ms": 133,
            "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
            "bottom_range_mm": 0.01,
            "bottom_sigma_mm": 0.05,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp": "2026-12-07T00:00:00Z",
            "timestamp_class": "captured",
            "timestamp_source": "synthetic",
            "source": "synthetic",
        },
        "after_release": None,
        "notes": "State logic only.",
    },
    {
        "case_id": "synthetic-rebound",
        "evidence_class": "synthetic",
        "source": "synthetic state-logic sequence",
        "expected_state": "not_seated",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.00446,
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "frames": 4,
            "window_span_ms": 133,
            "bottom_values_mm": [4.46, 4.46, 6.80, 6.80],
            "bottom_range_mm": 2.34,
            "bottom_sigma_mm": 1.20,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp": "2026-12-07T00:00:00Z",
            "timestamp_class": "captured",
            "timestamp_source": "synthetic",
            "source": "synthetic",
        },
        "after_release": None,
        "notes": "State logic only; the window disagrees (rebound).",
    },
    {
        "case_id": "synthetic-stale",
        "evidence_class": "synthetic",
        "source": "synthetic state-logic sequence",
        "expected_state": "unknown",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.00446,
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "dx_mm": 0.0,
            "width_mm": 128.0,
            "frames": 4,
            "window_span_ms": 5000,
            "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
            "bottom_range_mm": 0.01,
            "bottom_sigma_mm": 0.05,
            "object_present": True,
            "target_visible": True,
            "scene_shift": False,
            "mask_fragmented": False,
            "after_release": True,
            "timestamp": "2026-12-07T00:00:00Z",
            "timestamp_class": "captured",
            "timestamp_source": "synthetic",
            "source": "synthetic",
        },
        "after_release": None,
        "notes": "State logic only; 5000 ms window > 2000 ms.",
    },
    {
        "case_id": "synthetic-occluded",
        "evidence_class": "synthetic",
        "source": "synthetic state-logic sequence",
        "expected_state": "unknown",
        "b_measurement": {
            "kind": "depth",
            "measured_depth_m": 0.00446,
            "expected_depth_m": 0.00446,
            "tolerance_m": 0.002,
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "dx_mm": 0.0,
            "width_mm": 60.0,
            "frames": 4,
            "window_span_ms": 133,
            "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
            "bottom_range_mm": 0.01,
            "bottom_sigma_mm": 0.05,
            "object_present": True,
            "target_visible": False,
            "scene_shift": False,
            "mask_fragmented": True,
            "after_release": True,
            "timestamp": "2026-12-07T00:00:00Z",
            "timestamp_class": "captured",
            "timestamp_source": "synthetic",
            "source": "synthetic",
        },
        "after_release": None,
        "notes": "State logic only; fragmented/occluded mask.",
    },
]


EXPECTED_CONSTRUCTED = {
    "constructed-side-seated-single": ("success", "unknown"),
    "constructed-side-seated-window": ("success", "success"),
    "constructed-side-rim44": ("failure", "failure"),
    "constructed-side-rim24": ("failure", "failure"),
    "constructed-side-empty": ("failure", "failure"),
    "sim-slot-center": ("success", "success"),
    "sim-slot-offset2mm": ("unknown", "failure"),
    "sim-demo-chain": ("success", "failure"),
    "synthetic-seated-stable": ("success", "success"),
    "synthetic-rebound": ("success", "failure"),
    "synthetic-stale": ("success", "unknown"),
    "synthetic-occluded": ("success", "unknown"),
}

for _case in CONSTRUCTED:
    _case["expected_b"], _case["expected_c"] = EXPECTED_CONSTRUCTED[_case["case_id"]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(
            os.environ.get(
                "JCHENG_ROOT",
                str(Path(__file__).resolve().parents[5]),
            )
        ),
        help="workspace root containing jcheng-system, servo_session, ...",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data",
        help="output directory (default: ../data)",
    )
    args = parser.parse_args()
    root: Path = args.root.resolve()
    out: Path = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    sources = {}
    missing = []
    for key, rel in SOURCES.items():
        path = root / rel
        if not path.is_file():
            missing.append(rel)
            continue
        sources[key] = {
            "path": rel,
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
        }
    if missing:
        print("missing source files:")
        for rel in missing:
            print("  " + rel)
        return 2

    with (out / "sources.json").open("w", encoding="utf-8") as handle:
        json.dump(sources, handle, indent=1, sort_keys=True)
        handle.write("\n")

    with (out / "episodes.jsonl").open("w", encoding="utf-8") as handle:
        for record in EPISODES:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    with (out / "constructed.jsonl").open("w", encoding="utf-8") as handle:
        for record in CONSTRUCTED:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"wrote {len(EPISODES)} episodes, {len(CONSTRUCTED)} constructed cases")
    print(f"wrote {len(sources)} source hashes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
