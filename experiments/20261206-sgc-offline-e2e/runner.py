#!/usr/bin/env python3
"""Offline SGC E2E: scenario → applications consumer → skills replay → evidence.

This is a research experiment, not a product runtime. It shells out to the
skills CLI for the catalog export and the replay result, imports the
applications consumer adapter candidate, and writes an evidence JSONL that the
benchmark harness can read. It opens no device, DDS domain or network path and
it never authorizes motion.

The scenario is `reagent_transfer`; the four replay records are a tray/frame
plumbing instance, not the declared vial/rack task. No scenario success
condition is evaluated. Every result is an L4 replay of a historical record.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import yaml

CASES = (
    {
        "record_id": "rec.align.five-point-20261205",
        "skill": "precision.align",
        "version": "0.2.0",
        "binding": "binding.mock.piper6",
        "expected": "failed",
    },
    {
        "record_id": "rec.grasp.close581-20261201",
        "skill": "verification.verify_grasp",
        "version": "0.1.0",
        "binding": "binding.mock.piper6",
        "expected": "succeeded",
    },
    {
        "record_id": "rec.insertion.side-seated-20261205",
        "skill": "verification.verify_insertion",
        "version": "0.2.0",
        "binding": "binding.mock.piper6",
        "expected": "succeeded",
    },
    {
        "record_id": "rec.place.tray-failed-20261201",
        "skill": "manipulation.place",
        "version": "0.1.0",
        "binding": "binding.mock.piper6",
        "expected": "failed",
    },
)


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _manifest(skills: Path) -> dict[str, dict]:
    manifest = _load_yaml(skills / "replay" / "manifest.yaml")
    return {item["record_id"]: item for item in manifest["records"]}


def _run_skills(skills: Path, arguments: list[str]) -> str:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(skills / "src")
    completed = subprocess.run(
        [sys.executable, "-m", "jcheng_skills", *arguments],
        cwd=skills,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if completed.returncode != 0:
        raise SystemExit(
            f"skills CLI failed ({arguments[0]}): {completed.stderr.strip()}"
        )
    return completed.stdout


def _export_catalog(skills: Path, out: Path) -> Path:
    target = out / "catalog-export.json"
    _run_skills(
        skills,
        ["export-catalog", "--root", ".", "--output", str(target)],
    )
    return target


def _run_replay(skills: Path, case: dict) -> dict:
    record = skills / "replay" / "records" / f"{case['record_id']}.yaml"
    output = _run_skills(
        skills,
        [
            "test-provider",
            "--root",
            ".",
            "--skill",
            case["skill"],
            "--binding",
            case["binding"],
            "--provider",
            "replay.recorded",
            "--record",
            str(record),
            "--json",
        ],
    )
    return json.loads(output)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    scenarios = root / "jcheng-scenarios"
    skills = root / ".worktrees" / "skills-sgc-20261206"
    applications = root / ".worktrees" / "applications-sgc-20261206"
    sys.path.insert(0, str(applications / "src"))
    from jcheng_applications.skill_consumer import (
        CatalogSkillConsumer,
        application_action,
        build_invocation,
        consumer_result,
    )

    manifest = _manifest(skills)
    catalog_path = _export_catalog(skills, out)
    consumer = CatalogSkillConsumer.from_path(catalog_path)

    scenario_files = [
        scenarios / "scenarios" / "reagent_transfer" / name
        for name in (
            "scenario.yaml",
            "task.yaml",
            "evaluation.yaml",
            "capability-requirements.yaml",
        )
    ]
    scenario = _load_yaml(scenario_files[0])
    task = _load_yaml(scenario_files[1])
    evaluation = _load_yaml(scenario_files[2])

    run_id = "sgc-e2e-20261206"
    samples = []
    for case in CASES:
        entry = manifest[case["record_id"]]
        resolved = consumer.resolve(
            case["skill"], case["version"], case["binding"]
        )
        producer = _run_replay(skills, case)
        replay = producer["replay"]
        invocation = build_invocation(
            resolved,
            invocation_id=f"e2e-{case['record_id']}",
            run_id=run_id,
            observation={
                "source": "jcheng-skills replay record",
                "source_stamp": 0.0,
                "received_stamp": 1.0,
                "generation": 1,
                "valid": True,
                "max_age_ms": 1000,
            },
            inputs={
                "replay_record": {
                    "type": "text",
                    "unit": "text",
                    "value": case["record_id"],
                }
            },
            replay={
                "record_id": replay["record_id"],
                "record_sha256": replay["record_sha256"],
                "dataset_id": replay["dataset_id"],
            },
        )
        document = consumer_result(producer, invocation, resolved)
        verdict = consumer.validate_result(invocation, document, resolved)
        match = replay["recorded_status"] == case["expected"]
        samples.append(
            {
                "sample_id": f"sgc-e2e-{case['record_id']}",
                "trial": run_id,
                "classification_match": bool(match and verdict.accepted),
                "skill": case["skill"],
                "skill_version": case["version"],
                "binding": case["binding"],
                "record_id": case["record_id"],
                "record_sha256": replay["record_sha256"],
                "dataset_sha256": replay["dataset_sha256"],
                "recorded_status": replay["recorded_status"],
                "expected_status": case["expected"],
                "consumer_accepted": verdict.accepted,
                "consumer_checks": list(verdict.checks),
                "application_action": application_action(document),
                "data_source": "replay",
                "scenario_condition_assessed": False,
            }
        )

    samples_path = out / "samples.jsonl"
    samples_path.write_text(
        "\n".join(json.dumps(sample, sort_keys=True) for sample in samples) + "\n",
        encoding="utf-8",
    )
    scenario_evidence = {
        "scenario_id": scenario["id"],
        "scenario_version": scenario["version"],
        "task_id": task["id"],
        "evaluation_id": evaluation["id"],
        "instance": "tray/frame plumbing instance, not the vial/rack task",
        "files": [
            {"path": str(path.relative_to(root)), "sha256": _sha(path)}
            for path in scenario_files
        ],
        "catalog_export_sha256": _sha(catalog_path),
        "success_conditions_not_assessed": [
            item["id"] for item in task.get("success_conditions", [])
        ],
        "metrics_not_computed": [item["id"] for item in evaluation.get("metrics", [])],
    }
    (out / "scenario.json").write_text(
        json.dumps(scenario_evidence, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary = {
        "run_id": run_id,
        "samples": len(samples),
        "classification_matches": sum(1 for s in samples if s["classification_match"]),
        "consumer_accepted": sum(1 for s in samples if s["consumer_accepted"]),
        "data_source": "replay",
        "evidence_level": "L4",
        "scenario_success_assessed": False,
        "scenario_verification": scenario.get("verification"),
        "note": (
            "Offline scenario→applications→skills→replay plumbing only. "
            "No robot, camera, DDS or motion. The scenario remains Unverified."
        ),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
