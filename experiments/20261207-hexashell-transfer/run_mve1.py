#!/usr/bin/env python3
"""MVE-1 offline deterministic baseline: 2 mock devices x 2 tabletop layouts.

This harness deliberately reuses the existing applications components:

  * ``jcheng_applications.model`` / ``build_plan`` / ``recipe_from_mapping``
  * ``jcheng_applications.supervised.run_supervised``
  * the applications ``tests/mock_gateway.MockGatewayServer``
  * ``jcheng_applications.skill_consumer.CatalogSkillConsumer`` with the
    pinned catalog-export fixture
  * the ``jcheng-benchmark`` v1 runner (optional, ``--run-benchmark``)

It adds only what does not exist in the product repositories:
  * a class -> station task layer (no shipped skill takes a class or a zone);
  * a deterministic object-state acceptance model over mock command outcomes;
  * the two experiment layouts and the device binding config.

No device, DDS domain, camera, ROS process or network endpoint is used. The
only network endpoint is the loopback mock gateway from the applications test
fixture (127.0.0.1, ephemeral port).

Outputs (all under --out):
  mve1-cases.jsonl
  mve1-summary.json
  mve1-manifest.json
  benchmark-suite.yaml
  benchmark-samples.jsonl
  benchmark-report.json / benchmark-report.md   (when the benchmark runs)

Exit codes: 0 all selected cases matched their expected classification and
the benchmark produced a report; 1 a case or benchmark check failed; 2 usage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Mapping, Sequence

import yaml

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def sha256_json(payload: Any) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(data.encode("utf-8")).hexdigest()


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), sort_keys=True, ensure_ascii=False) + "\n")


def repo_state(root: Path) -> dict[str, Any]:
    head = ""
    dirty = -1
    try:
        head = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        ).stdout.strip()
        dirty = len(
            subprocess.run(
                ["git", "-C", str(root), "status", "--porcelain"],
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            ).stdout.splitlines()
        )
    except Exception as error:  # provenance is best-effort
        head = f"unavailable: {error}"
    return {"head": head, "dirty_entries": dirty}


# ---------------------------------------------------------------------------
# task-layer helpers (the part that does not exist in the product repos)
# ---------------------------------------------------------------------------


def _station_point(station: Mapping[str, Any]) -> tuple[float, float]:
    pose = station["pose"]
    return float(pose["x_m"]), float(pose["y_m"])


def inside_footprint(
    xy: tuple[float, float], station: Mapping[str, Any]
) -> bool:
    px, py = _station_point(station)
    fx = float(station["footprint_m"]["x_m"])
    fy = float(station["footprint_m"]["y_m"])
    return abs(xy[0] - px) <= fx / 2.0 and abs(xy[1] - py) <= fy / 2.0


def inside_workspace(point: Mapping[str, Any], workspace: Mapping[str, Any]) -> bool:
    try:
        x = float(point["x"])
        y = float(point["y"])
        z = float(point["z"])
    except (KeyError, TypeError, ValueError):
        return False
    return (
        workspace["x"][0] <= x <= workspace["x"][1]
        and workspace["y"][0] <= y <= workspace["y"][1]
        and workspace["z"][0] <= z <= workspace["z"][1]
    )


def synthetic_objects(
    scene: Mapping[str, Any],
    scene_config: Mapping[str, Any],
    seed: int,
    case: str,
) -> list[dict[str, Any]]:
    """Objects for one case. Deterministic, explicitly synthetic."""

    if case == "no-target":
        return []
    pick = scene["stations"]["pick_surface"]["pose"]
    offsets = scene_config["object_offsets_m"]
    jitter = scene_config["jitter_m"]
    # Ten seeds across a small grid inside the pick footprint.
    dx = ((seed % 5) - 2) * float(jitter["x"])
    dy = ((seed // 5) % 3 - 1) * float(jitter["y"])
    objects = [
        {
            "id": "ore-001",
            "class": "ore",
            "width_m": float(scene_config["object_width_m"]),
            "position_m": {
                "x": float(pick["x_m"]) + dx,
                "y": float(pick["y_m"]) + float(offsets["ore"]["y"]) + dy,
                "z": float(scene_config["table_z_m"]),
            },
            "reachable": True,
        },
        {
            "id": "gangue-001",
            "class": "gangue",
            "width_m": float(scene_config["object_width_m"]),
            "position_m": {
                "x": float(pick["x_m"]) + dx,
                "y": float(pick["y_m"]) + float(offsets["gangue"]["y"]) + dy,
                "z": float(scene_config["table_z_m"]),
            },
            "reachable": True,
        },
    ]
    if case == "unreachable":
        objects[0]["position_m"]["x"] = 0.60
        objects[0]["reachable"] = False
    if case == "capability-boundary":
        objects[0]["width_m"] = 0.080
    return objects


def build_targets(
    objects: Sequence[Mapping[str, Any]],
    device: Mapping[str, Any],
    scene: Mapping[str, Any],
    task: Mapping[str, Any],
) -> list[dict[str, Any]]:
    class_to_station = scene["class_to_station"] if "class_to_station" in scene else task["class_to_station"]
    targets = []
    for item in objects:
        station_id = class_to_station[item["class"]]
        station = scene["stations"][station_id]
        targets.append(
            {
                "object_id": item["id"],
                "class": item["class"],
                "station_id": station_id,
                "position_m": dict(item["position_m"]),
                "station_pose": dict(station["pose"]),
                "joint_names": list(device["joint_names"]),
                "pre_grasp_joint_positions": list(device["pre_grasp_joint_positions"]),
                "transfer_joint_positions": list(device["transfer_joint_positions"]),
                "gripper_close": float(device["gripper_close"]),
                "gripper_open": float(device["gripper_open"]),
            }
        )
    return targets


def _gripper(position: float) -> dict[str, Any]:
    return {
        "gripper": {
            "position_rad": float(position),
            "max_velocity_rad_s": 0.1,
            "duration_s": 0.5,
            "verify_bus": True,
        }
    }


def build_recipe_mapping(
    targets: Sequence[Mapping[str, Any]],
    contract_hash: str,
) -> dict[str, Any]:
    steps: list[dict[str, Any]] = [
        {
            "name": "home-initial",
            "kind": "HOME",
            "profile": "step",
            "scopes": ["arm"],
            "params": {"verify_bus": True},
        }
    ]
    for target in targets:
        tag = str(target["object_id"])
        names = list(target["joint_names"])
        steps.extend(
            [
                {
                    "name": f"pre-grasp-{tag}",
                    "kind": "JOINT_STEP",
                    "profile": "step",
                    "scopes": ["arm"],
                    "params": {
                        "joint_names": names,
                        "target_positions": list(target["pre_grasp_joint_positions"]),
                        "verify_bus": True,
                        "duration_s": 1.0,
                    },
                },
                {
                    "name": f"grasp-{tag}",
                    "kind": "GRIPPER",
                    "profile": "gripper",
                    "scopes": ["gripper"],
                    "params": _gripper(target["gripper_close"]),
                },
                {
                    "name": f"transfer-{tag}",
                    "kind": "JOINT_STEP",
                    "profile": "step",
                    "scopes": ["arm"],
                    "params": {
                        "joint_names": names,
                        "target_positions": list(target["transfer_joint_positions"]),
                        "verify_bus": True,
                        "duration_s": 1.0,
                    },
                },
                {
                    "name": f"place-{tag}",
                    "kind": "GRIPPER",
                    "profile": "gripper",
                    "scopes": ["gripper"],
                    "params": _gripper(target["gripper_open"]),
                },
            ]
        )
    steps.append(
        {
            "name": "home-return",
            "kind": "HOME",
            "profile": "step",
            "scopes": ["arm"],
            "params": {"verify_bus": True},
        }
    )
    return {
        "name": "hexashell-mve1-category-sort",
        "version": "0.1.0",
        "description": (
            "MVE-1 fixed task graph: home, then per-object pre-grasp/grasp/"
            "transfer/place, then home. Mock-only, placeholder poses."
        ),
        "contract_hash": contract_hash,
        "scopes": ["arm", "gripper"],
        "steps": steps,
    }


def object_states(
    targets: Sequence[Mapping[str, Any]], steps: Sequence[Mapping[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Apply the completed recipe steps to a deterministic object model."""

    state = {
        target["object_id"]: {
            "held": False,
            "released": False,
            "station_id": None,
            "position_m": dict(target["position_m"]),
        }
        for target in targets
    }
    for index, target in enumerate(targets):
        base = 1 + 4 * index
        oid = target["object_id"]
        if base + 3 >= len(steps):
            break
        if steps[base]["outcome"] != "COMPLETED":
            break
        if steps[base + 1]["outcome"] != "COMPLETED":
            break
        state[oid]["held"] = True
        if steps[base + 2]["outcome"] != "COMPLETED":
            break
        station = target["station_pose"]
        state[oid]["position_m"] = {
            "x": float(station["x_m"]),
            "y": float(station["y_m"]),
            "z": float(station["z_m"]),
            "frame": "experiment_layout",
        }
        if steps[base + 3]["outcome"] != "COMPLETED":
            break
        state[oid]["held"] = False
        state[oid]["released"] = True
        state[oid]["station_id"] = target["station_id"]
    return state


def accept(
    targets: Sequence[Mapping[str, Any]],
    states: Mapping[str, Mapping[str, Any]],
    scene: Mapping[str, Any],
    run_state: str,
) -> tuple[bool, list[dict[str, Any]]]:
    checks: list[dict[str, Any]] = []
    if run_state != "SUCCEEDED":
        checks.append({"check": "run_state", "ok": False, "detail": run_state})
    for target in targets:
        oid = target["object_id"]
        item = states[oid]
        station = scene["stations"][target["station_id"]]
        position = (float(item["position_m"]["x"]), float(item["position_m"]["y"]))
        in_zone = inside_footprint(position, station)
        released = bool(item["released"])
        correct_station = item["station_id"] == target["station_id"]
        ok = in_zone and released and correct_station
        checks.append(
            {
                "check": f"object:{oid}",
                "ok": ok,
                "expected_station": target["station_id"],
                "actual_station": item["station_id"],
                "released": released,
                "in_footprint": in_zone,
                "final_xy_m": [round(position[0], 6), round(position[1], 6)],
            }
        )
    if len(checks) == 0:
        checks.append({"check": "objects", "ok": False, "detail": "no objects"})
    return all(item["ok"] for item in checks), checks


def classify_run(
    case: str,
    state: str,
    abort_reason: str | None,
    steps: Sequence[Mapping[str, Any]],
) -> str:
    if case == "no-target":
        return "NO_TARGET"
    if case == "unreachable":
        return "UNREACHABLE"
    if state == "SUCCEEDED":
        return "SUCCEEDED"
    if state == "ABORTED" and "authorization" in str(abort_reason or ""):
        return "AUTHORIZATION_FAILED"
    last = steps[-1] if steps else None
    if last is not None and last.get("outcome") == "TIMEOUT":
        return "TIMEOUT"
    if last is not None and last.get("outcome") == "ABORTED":
        return "STOP_REQUESTED"
    if last is not None and last.get("outcome") == "REJECTED":
        return "GRASP_FAILED"
    return "RUN_FAILED"


# ---------------------------------------------------------------------------
# per-group run
# ---------------------------------------------------------------------------


def resolve_skills(
    consumer: Any,
    device: Mapping[str, Any],
    skills: Mapping[str, str],
) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for skill_id, version in skills.items():
        try:
            resolved = consumer.resolve(skill_id, version, device["binding_id"])
            rows[skill_id] = {
                "status": "resolved",
                "version": version,
                "binding_id": device["binding_id"],
                "binding_hash": resolved.binding_hash,
                "provider_id": resolved.provider_id,
                "provider_kind": resolved.provider_kind,
                "evidence_class": resolved.evidence_class,
                "required_postconditions": list(resolved.required_postconditions),
            }
        except Exception as error:  # SkillConsumerError and friends
            rows[skill_id] = {
                "status": "error",
                "version": version,
                "binding_id": device["binding_id"],
                "error": f"{type(error).__name__}: {error}",
            }
    return rows


def run_group(
    *,
    device_id: str,
    scene_id: str,
    device: Mapping[str, Any],
    scene_config: Mapping[str, Any],
    scene: Mapping[str, Any],
    task: Mapping[str, Any],
    consumer: Any,
    apps_root: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    # Imported here so the module path is the caller-provided applications tree.
    import ore_sorting_mock_task as ore
    from jcheng_applications.model import recipe_from_mapping

    group = f"{device_id}|{scene_id}"
    resolution = resolve_skills(consumer, device, task["skills"])
    rows: list[dict[str, Any]] = []

    normal_seeds = [int(seed) for seed in task["cases"]["normal_seeds"]]
    special_cases = list(task["cases"]["special"])

    def run_one(case: str, seed: int | None) -> dict[str, Any]:
        objects = synthetic_objects(scene, scene_config, seed or 0, case)
        base = {
            "sample_id": f"{group}|{case}" + (f"|seed-{seed}" if seed is not None else ""),
            "trial": group,
            "device": device_id,
            "scene": scene_id,
            "case": case,
            "seed": seed,
            "data_source": "synthetic",
            "backend": "applications-mock-gateway",
            "binding_id": device["binding_id"],
            "profile_id": device["profile_id"],
            "skill_versions": dict(task["skills"]),
            "task_id": task["task_id"],
            "task_version": task["task_version"],
            "acceptance_id": task["acceptance"]["id"],
            "objects": [{k: item[k] for k in ("id", "class", "width_m", "position_m")} for item in objects],
            "limitations": list(task["limitations"]),
        }

        # Pre-execution gates that do not need the gateway.
        if case == "no-target":
            return {**base, "status": "NO_TARGET", "success": False,
                    "reason": "no object in the synthetic observation",
                    "run": None, "acceptance": {"passed": False, "checks": []},
                    "recipe_sha256": None, "plan_steps": None}
        unreachable = [
            item for item in objects
            if item["reachable"] is not True
            or not inside_workspace(item["position_m"], device["workspace"])
        ]
        if unreachable:
            return {**base, "status": "UNREACHABLE", "success": False,
                    "reason": "object outside the declared mock workspace or not reachable",
                    "run": None, "acceptance": {"passed": False, "checks": []},
                    "recipe_sha256": None, "plan_steps": None}
        too_wide = [item for item in objects if float(item["width_m"]) > float(device["aperture_max_m"])]
        if too_wide:
            return {**base, "status": "CAPABILITY_UNMET", "success": False,
                    "reason": f"width {too_wide[0]['width_m']} m exceeds aperture {device['aperture_max_m']} m",
                    "run": None, "acceptance": {"passed": False, "checks": []},
                    "recipe_sha256": None, "plan_steps": None}

        targets = build_targets(objects, device, scene, task)
        mapping = build_recipe_mapping(targets, ore.CONTRACT_HASH)
        recipe = recipe_from_mapping(mapping, source="hexashell_mve1")
        recipe_sha = sha256_json(mapping)
        plan = ore.reference.build_plan(recipe, task["task_id"])

        outcomes = ore._scripted_outcomes(case)
        approved = case != "authorization-failure"
        run = ore._run_recipe(
            recipe,
            run_id=f"mve1-{device_id}-{scene_id}-{case}" + (f"-{seed}" if seed is not None else ""),
            outcomes=outcomes,
            approved=approved,
        )
        status = classify_run(case, run["state"], run.get("abort_reason"), run["steps"])
        if case == "capability-boundary":
            status = "SUCCEEDED" if run["state"] == "SUCCEEDED" else status
        states = object_states(targets, run["steps"])
        passed, checks = accept(targets, states, scene, run["state"])
        success = status == "SUCCEEDED" and passed
        return {
            **base,
            "status": status,
            "success": success,
            "reason": None if success else (run.get("abort_reason") or "acceptance failed"),
            "run": {
                "state": run["state"],
                "abort_reason": run.get("abort_reason"),
                "steps": run["steps"],
                "lease": run.get("lease"),
                "request_counts": run.get("request_counts"),
            },
            "object_states": states,
            "acceptance": {"passed": passed, "checks": checks},
            "recipe_sha256": recipe_sha,
            "plan_steps": len(plan.steps),
        }

    for seed in normal_seeds:
        rows.append(run_one("normal", seed))
    for case in special_cases:
        rows.append(run_one(case, None))

    normals = [row for row in rows if row["case"] == "normal"]
    summary = {
        "group": group,
        "device": device_id,
        "scene": scene_id,
        "binding_id": device["binding_id"],
        "profile_id": device["profile_id"],
        "skill_resolution": resolution,
        "normal": {
            "attempted": len(normals),
            "success": sum(1 for row in normals if row["success"]),
            "status_counts": _counts(row["status"] for row in normals),
            "acceptance_failures": sum(1 for row in normals if not row["acceptance"]["passed"]),
            "recipe_sha256": normals[0]["recipe_sha256"] if normals else None,
        },
        "special": {
            case: {
                "status": next(row["status"] for row in rows if row["case"] == case),
                "success": next(row["success"] for row in rows if row["case"] == case),
            }
            for case in special_cases
        },
    }
    return rows, summary


def _counts(values: Sequence[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


# ---------------------------------------------------------------------------
# benchmark
# ---------------------------------------------------------------------------


def write_benchmark_inputs(
    out: Path, task: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]
) -> tuple[Path, Path]:
    normal_rows = [row for row in rows if row["case"] == "normal"]
    samples_path = out / "benchmark-samples.jsonl"
    write_jsonl(
        samples_path,
        [
            {
                "sample_id": row["sample_id"],
                "trial": row["trial"],
                "success": bool(row["success"]),
                "device": row["device"],
                "scene": row["scene"],
                "seed": row["seed"],
                "status": row["status"],
            }
            for row in normal_rows
        ],
    )
    suite = {
        "schema_version": 1,
        "suite": "hexashell-mve1-cross-device-v1",
        "title": "HexaShell MVE-1 cross-device categorical sorting (mock)",
        "level": "L2",
        "data_source": "mock",
        "description": (
            "Deterministic mock baseline: 10 seeds per device x layout cell, "
            "one fixed task graph, skill versions and acceptance function. "
            "Task semantics only; no perception, contact or physics."
        ),
        "min_samples": len(normal_rows),
        "sample_unit": "trial",
        "min_groups": 4,
        "metrics": [
            {
                "id": "task_success_rate",
                "kind": "success_rate",
                "source": "success",
                "unit": "ratio",
            }
        ],
        "thresholds": [],
        "limitations": [
            "Mock gateway only; a success is a deterministic command/state model.",
            "No camera, perception, IK, contact, friction or physics.",
            "The four trial cells are device x layout; they are not independent hardware trials.",
            "No threshold is registered, so the benchmark result is informational.",
        ],
    }
    suite_path = out / "benchmark-suite.yaml"
    suite_path.write_text(
        yaml.safe_dump(suite, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    return suite_path, samples_path


def run_benchmark(
    out: Path, benchmark_root: Path, suite_path: Path, samples_path: Path
) -> dict[str, Any]:
    report_path = out / "benchmark-report.json"
    markdown_path = out / "benchmark-report.md"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(benchmark_root / "src") + (
        ":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    command = [
        sys.executable,
        "-m",
        "jcheng_benchmark",
        "run",
        "--spec",
        suite_path.name,
        "--data",
        samples_path.name,
        "--json",
        report_path.name,
        "--markdown",
        markdown_path.name,
        "--operator",
        "mve1-harness",
        "--host",
        "offline-workstation",
        "--note",
        "MVE-1 deterministic mock baseline; four device x layout cells.",
    ]
    completed = subprocess.run(
        command, cwd=out, env=env, capture_output=True, text=True, timeout=60
    )
    report = None
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
    return {
        "command": " ".join(command),
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
        "report_path": report_path.name if report_path.exists() else None,
        "result": (report or {}).get("result"),
        "result_reason": (report or {}).get("result_reason"),
        "groups": (report or {}).get("groups"),
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--applications-root", required=True, type=Path)
    parser.add_argument("--skills-root", required=True, type=Path)
    parser.add_argument("--benchmark-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--config-dir", default=str(HERE / "config"), type=Path)
    parser.add_argument(
        "--repository-sha",
        action="append",
        default=[],
        metavar="NAME=SHA",
        help="fixed repository revision recorded in the manifest",
    )
    parser.add_argument("--run-benchmark", action="store_true", default=True)
    parser.add_argument("--skip-benchmark", dest="run_benchmark", action="store_false")
    args = parser.parse_args(argv)

    apps_root = args.applications_root.resolve()
    skills_root = args.skills_root.resolve()
    bench_root = args.benchmark_root.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    # Load the applications runtime exactly as the product reference scripts do.
    sys.path.insert(0, str(apps_root / "src"))
    sys.path.insert(0, str(apps_root / "scripts"))
    sys.path.insert(0, str(apps_root / "tests"))
    import ore_sorting_mock_task as ore  # noqa: E402
    from jcheng_applications.skill_consumer import CatalogSkillConsumer  # noqa: E402

    devices_doc = load_yaml(args.config_dir / "devices.yaml")
    scenes_doc = load_yaml(args.config_dir / "scenes.yaml")
    task = load_yaml(args.config_dir / "task.yaml")

    catalog_path = apps_root / "tests" / "fixtures" / "skill_consumer" / "catalog-export.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    consumer = CatalogSkillConsumer(catalog)

    all_rows: list[dict[str, Any]] = []
    group_summaries: list[dict[str, Any]] = []
    for device_id, device in devices_doc["devices"].items():
        for scene_id, scene_config in scenes_doc["scenes"].items():
            scene = {
                "class_to_station": scenes_doc["class_to_station"],
                "stations": scene_config["stations"],
            }
            rows, summary = run_group(
                device_id=device_id,
                scene_id=scene_id,
                device=device,
                scene_config=scenes_doc,
                scene=scene,
                task=task,
                consumer=consumer,
                apps_root=apps_root,
            )
            all_rows.extend(rows)
            group_summaries.append(summary)
            print(
                f"{device_id}|{scene_id}: normal {summary['normal']['success']}/"
                f"{summary['normal']['attempted']}; "
                f"skills {sum(1 for v in summary['skill_resolution'].values() if v['status'] == 'resolved')}/"
                f"{len(summary['skill_resolution'])}"
            )

    write_jsonl(out / "mve1-cases.jsonl", all_rows)

    # Expected-classification checks for the special cases.
    expected_failures: list[str] = []
    for summary in group_summaries:
        device = summary["device"]
        expected = task["expected_status"].get(device, {}).get("capability-boundary")
        observed = summary["special"]["capability-boundary"]["status"]
        if expected and observed != expected:
            expected_failures.append(
                f"{summary['group']}: capability-boundary expected {expected}, got {observed}"
            )
        for case, expected_status in {
            "no-target": "NO_TARGET",
            "unreachable": "UNREACHABLE",
            "grasp-failure": "GRASP_FAILED",
            "timeout": "TIMEOUT",
            "stop-request": "STOP_REQUESTED",
            "authorization-failure": "AUTHORIZATION_FAILED",
        }.items():
            observed_status = summary["special"][case]["status"]
            if observed_status != expected_status:
                expected_failures.append(
                    f"{summary['group']}: {case} expected {expected_status}, got {observed_status}"
                )

    suite_path, samples_path = write_benchmark_inputs(out, task, all_rows)
    benchmark = None
    if args.run_benchmark:
        benchmark = run_benchmark(out, bench_root, suite_path, samples_path)

    repository_shas: dict[str, str] = {}
    for spec in args.repository_sha:
        if "=" not in spec:
            parser.error(f"--repository-sha needs NAME=SHA, got {spec!r}")
        name, sha = spec.split("=", 1)
        repository_shas[name] = sha
    manifest = {
        "schema": "jcheng.research.mve1.manifest.v1",
        "created_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "data_source": "synthetic",
        "backend": "applications-mock-gateway",
        "task": {
            "id": task["task_id"],
            "version": task["task_version"],
            "graph_sha256": sha256_json(task["task_graph"]),
            "skills": dict(task["skills"]),
            "acceptance": task["acceptance"],
        },
        "config": {
            "devices_sha256": sha256_file(args.config_dir / "devices.yaml"),
            "scenes_sha256": sha256_file(args.config_dir / "scenes.yaml"),
            "task_sha256": sha256_file(args.config_dir / "task.yaml"),
            "harness_sha256": sha256_file(Path(__file__)),
        },
        "catalog": {
            "path": "jcheng-applications/tests/fixtures/skill_consumer/catalog-export.json",
            "sha256": sha256_file(catalog_path),
            "source": catalog.get("source"),
        },
        "repositories": {
            "applications": repo_state(apps_root),
            "skills": repo_state(skills_root),
            "benchmark": repo_state(bench_root),
            "declared_shas": dict(sorted(repository_shas.items())),
        },
        "groups": [
            {
                "group": summary["group"],
                "device": summary["device"],
                "scene": summary["scene"],
                "binding_id": summary["binding_id"],
                "profile_id": summary["profile_id"],
                "normal": summary["normal"],
                "special": summary["special"],
                "skill_resolution": {
                    skill: {
                        "status": value["status"],
                        "binding_hash": value.get("binding_hash"),
                        "provider_kind": value.get("provider_kind"),
                        "required_postconditions": value.get("required_postconditions"),
                        "error": value.get("error"),
                    }
                    for skill, value in summary["skill_resolution"].items()
                },
            }
            for summary in group_summaries
        ],
        "benchmark": benchmark,
        "expected_classification_failures": expected_failures,
        "limitations": list(task["limitations"])
        + [
            "No common task-level simulation backend exists for both devices; the loopback mock gateway is the only shared backend.",
            "The real PiPER X binding is not admitted; the piper6 mock binding is used.",
            "The published ore_sorting geometry is outside the ArmPi mock workspace; L1/L2 are scaled experiment fixtures.",
            "The recipe is open-loop: object positions are not fed into motion, only into acceptance.",
            "The skill consumer resolves and validates catalog records but does not execute skills.",
        ],
    }
    write_json(out / "mve1-manifest.json", manifest)

    overall = {
        "groups": len(group_summaries),
        "cases": len(all_rows),
        "normal_attempted": sum(s["normal"]["attempted"] for s in group_summaries),
        "normal_success": sum(s["normal"]["success"] for s in group_summaries),
        "skills_resolved": sum(
            1
            for s in group_summaries
            for v in s["skill_resolution"].values()
            if v["status"] == "resolved"
        ),
        "skills_attempted": sum(
            len(s["skill_resolution"]) for s in group_summaries
        ),
        "expected_classification_failures": expected_failures,
        "benchmark": benchmark,
        "group_summaries": group_summaries,
    }
    write_json(out / "mve1-summary.json", overall)

    print(
        f"normal success {overall['normal_success']}/{overall['normal_attempted']}; "
        f"skills resolved {overall['skills_resolved']}/{overall['skills_attempted']}; "
        f"benchmark {(benchmark or {}).get('result')}"
    )
    if expected_failures:
        for item in expected_failures:
            print(f"EXPECTATION FAILURE: {item}", file=sys.stderr)
        return 1
    if benchmark is not None and benchmark.get("result") not in {"inconclusive", "pass"}:
        print(
            f"benchmark result {benchmark.get('result')!r}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
