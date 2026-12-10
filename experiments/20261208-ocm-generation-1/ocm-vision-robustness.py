#!/usr/bin/env python3
"""Replay frozen RGB-D captures through the OCM camera observer with input faults."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np


FROZEN_SHA = "868e196b880e63da6da47f06964e48f9b1383316"
SIDE = "side_oblique"
TOP = "top_oblique"
SCENARIOS = ("held_xy_yaw", "held_xy_smooth", "held_friction_yaw", "held_yaw_smooth")
FAULTS = (
    ("nominal", "clean", None),
    ("side_only", "view_depth_loss", TOP),
    ("top_only", "view_depth_loss", SIDE),
    ("red_mask_side", "partial_occlusion", SIDE),
    ("red_mask_both", "partial_occlusion", "both"),
    ("blur_5_px", "blur", 5),
    ("blur_11_px", "blur", 11),
    ("blur_21_px", "blur", 21),
    ("depth_noise_0_1_mm", "depth_noise", 0.0001),
    ("depth_noise_0_5_mm", "depth_noise", 0.0005),
    ("depth_noise_1_mm", "depth_noise", 0.001),
    ("depth_dropout_25_percent", "depth_dropout", 0.25),
    ("depth_dropout_75_percent", "depth_dropout", 0.75),
    ("depth_dropout_all", "depth_dropout", 1.0),
    ("brightness_70_percent", "brightness", 0.70),
    ("brightness_40_percent", "brightness", 0.40),
    ("top_camera_bias_0_5_mm", "top_calibration_bias", 0.0005),
    ("top_camera_bias_2_5_mm", "top_calibration_bias", 0.0025),
    ("top_camera_bias_only_top_2_5_mm", "top_calibration_bias_only_top", 0.0025),
)
LIMIT_MM = 0.4  # OCM's existing model-level lateral target


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


class ReplayRenderer:
    """Adapter for the image acquisition boundary of the existing observer."""

    def __init__(self, frames):
        self.frames = frames
        self.camera = None
        self.depth_enabled = False

    def update_scene(self, state, camera):
        self.camera = camera

    def render(self):
        return self.frames[self.camera][int(self.depth_enabled)].copy()

    def enable_depth_rendering(self):
        self.depth_enabled = True

    def disable_depth_rendering(self):
        self.depth_enabled = False


def blur_horizontal(rgb, width):
    radius = width // 2
    padded = np.pad(rgb, ((0, 0), (radius, radius), (0, 0)), mode="edge")
    sums = np.cumsum(padded, axis=1, dtype=np.uint32)
    sums = np.pad(sums, ((0, 0), (1, 0), (0, 0)))
    return np.rint((sums[:, width:] - sums[:, :-width]) / width).astype(np.uint8)


def mask_red_region(rgb):
    red = (rgb[:, :, 0] > 125) & (rgb[:, :, 1] < 65) & (rgb[:, :, 2] < 65)
    rows, cols = np.where(red)
    if rows.size:
        row_start, row_end = rows.min(), rows.max() + 1
        col_start, col_end = cols.min(), cols.max() + 1
        rgb[row_start:row_end, col_start:col_end] = 0


def perturb(frames, fault, seed):
    name, kind, value = fault
    result = {}
    for camera, (raw_rgb, raw_depth) in frames.items():
        raw_seed = f"{seed}/{name}/{camera}".encode()
        rng = np.random.default_rng(int.from_bytes(hashlib.sha256(raw_seed).digest()[:8], "big"))
        rgb, depth = raw_rgb.copy(), raw_depth.copy()
        if (kind == "view_depth_loss" and camera == value) or (
            kind == "top_calibration_bias_only_top" and camera == SIDE
        ):
            depth.fill(np.nan)
        elif kind == "partial_occlusion" and value in (camera, "both"):
            mask_red_region(rgb)
        elif kind == "blur":
            rgb = blur_horizontal(rgb, value)
        elif kind == "depth_noise":
            depth += rng.normal(scale=value, size=depth.shape).astype(depth.dtype)
        elif kind == "depth_dropout":
            depth[rng.random(depth.shape) < value] = np.nan
        elif kind == "brightness":
            rgb = np.rint(rgb * value).astype(np.uint8)
        result[camera] = (rgb, depth)
    return result


def verified_inputs(root, case, source_files):
    directory = root / ("review-nominal" if case == "nominal" else f"robustness-captures-{case}")
    manifest = read_json(directory / "manifest.json")
    if manifest["base_git_head"] != FROZEN_SHA or manifest["engine"]["mujoco"] != "3.17.0":
        raise ValueError(f"unexpected capture revision or engine for {case}")
    for name, sha in source_files.items():
        if manifest["source_sha256"][name] != sha:
            raise ValueError(f"estimator changed since capture: {name}")
    trial = f"{case}-B3"
    raw_names = [f"{trial}.json"]
    for tick in range(2):
        raw_names.extend(f"frames/{trial}/tick-{tick}/{camera}.npz" for camera in (SIDE, TOP))
    if any(digest(directory / item) != manifest["artifacts"][item] for item in raw_names):
        raise ValueError(f"input checksum mismatch for {case}")
    run = read_json(directory / f"{trial}.json")
    return directory, run, {name: manifest["artifacts"][name] for name in raw_names}


def score(pose, meta, truth_state, ocm):
    if pose is None:
        return {"observer_valid": False, "admitted": False, "reason": meta["reason"]}
    tray, slot = pose
    tray_truth = np.asarray(truth_state["T_B_O_truth"])
    relative_truth = np.asarray(truth_state["T_S_O_truth"])
    relative = ocm.rel_pose(slot, tray)
    pose_error = relative[:3, 3] - relative_truth[:3, 3]
    uncertainty = float(meta["uncertainty_m"])
    return {
        "observer_valid": True,
        "admitted": uncertainty <= 0.002,
        "reason": "ADMITTED" if uncertainty <= 0.002 else "UNCERTAINTY_OVER_BUDGET",
        "tray_view": meta["tray_view"],
        "slot_view": meta["slot_view"],
        "relative_xy_error_mm": float(np.linalg.norm(pose_error[:2]) * 1000),
        "relative_z_error_mm": float(abs(pose_error[2]) * 1000),
        "relative_rotation_error_deg": ocm.rotation_deg(relative_truth[:3, :3].T @ relative[:3, :3]),
        "tray_world_error_mm": float(np.linalg.norm(tray_truth[:3, 3] - tray[:3, 3]) * 1000),
        "policy_uncertainty_mm": uncertainty * 1000,
    }


def summarize(rows):
    accepted = [row for row in rows if row["admitted"]]
    return {
        "observations": len(rows),
        "valid": sum(row["observer_valid"] for row in rows),
        "admitted": len(accepted),
        "signal_above_level_d_among_admitted": sum(
            row["relative_xy_error_mm"] > LIMIT_MM for row in accepted
        ),
        "max_relative_xy_error_mm": max((row["relative_xy_error_mm"] for row in accepted), default=None),
        "max_tray_world_error_mm": max((row["tray_world_error_mm"] for row in accepted), default=None),
        "max_relative_rotation_error_deg": max(
            (row["relative_rotation_error_deg"] for row in accepted), default=None
        ),
        "max_relative_z_error_mm": max((row["relative_z_error_mm"] for row in accepted), default=None),
        "reasons": dict(Counter(row["reason"] for row in rows)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulation", required=True, type=Path)
    parser.add_argument("--capture-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.simulation.resolve() / "scripts"))
    ocm = importlib.import_module("ocm_mujoco")

    width, height = ocm.RENDER_SIZE
    focal = height / (2 * np.tan(np.deg2rad(ocm.FOVY / 2)))
    intrinsics = ocm.Intrinsics(width, height, focal)
    source_files = {name: digest(args.simulation / "scripts" / name)
                    for name in ("ocm_mujoco.py", "ocm_rgbd.py")}
    provenance, results = {}, {fault[0]: [] for fault in FAULTS}
    for case in ("nominal", *SCENARIOS):
        directory, trial, provenance[case] = verified_inputs(args.capture_root, case, source_files)
        for tick in range(2):
            capture = directory / f"frames/{case}-B3/tick-{tick}"
            frames = {}
            for camera in (SIDE, TOP):
                with np.load(capture / f"{camera}.npz") as arrays:
                    frames[camera] = (arrays["rgb"], arrays["depth_m"])
            original = trial["result"]["observations"][tick]
            truth = trial["trajectory"][original["state_index"]]
            for fault in FAULTS:
                name, kind, magnitude = fault
                changed = perturb(frames, fault, f"{case}/tick-{tick}")
                source = SimpleNamespace(renderer=ReplayRenderer(changed), intrinsics=intrinsics)
                calibration_override = {}
                if kind.startswith("top_calibration_bias"):
                    transform, axes = ocm.CALIBRATION[TOP]
                    transform = transform.copy()
                    transform[0, 3] += magnitude
                    calibration_override[TOP] = (transform, axes)
                with patch.dict(ocm.CALIBRATION, calibration_override):
                    pose, meta = ocm.Camera.observe(source, None, "none")
                if name == "nominal":
                    if original["valid"] != meta["valid"]:
                        raise ValueError(f"control changed validity for {case}/tick-{tick}")
                    if pose is not None:
                        np.testing.assert_allclose(pose[0], original["T_B_O"], atol=1e-10)
                        np.testing.assert_allclose(
                            ocm.rel_pose(pose[1], pose[0]), original["T_S_O"], atol=1e-10
                        )
                results[name].append({"case": case, "tick": tick, **score(pose, meta, truth, ocm)})

    bundle = {
        "simulation_sha": FROZEN_SHA,
        "engine_for_captures": "MuJoCo 3.17.0",
        "replay_numpy_version": np.__version__,
        "script_sha256": digest(Path(__file__)),
        "source_files": source_files,
        "input_provenance": provenance,
        "assumptions": {
            "faults": [list(item) for item in FAULTS],
            "capture_cases": 5,
            "ticks_per_case": 2,
            "level_d_diagnostic_mm": LIMIT_MM,
            "scope": "Offline paired replay of previously rendered observations. No control commands.",
        },
        "summary": {key: summarize(rows) for key, rows in results.items()},
        "observations": results,
    }
    with args.out.open("x") as out:
        json.dump(bundle, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
