#!/usr/bin/env python3
"""Offline SGC E2E: scenario → applications consumer → skills replay → evidence.

This is a research experiment, not a product runtime. It shells out to the
skills CLI, imports the applications consumer adapter candidate, and writes an
evidence JSONL that the benchmark harness can read. It opens no device, DDS
domain or network path and it never authorizes motion.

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
        "postconditions": ("alignment_measured",),
        "expected": "failed",
    },
    {
        "record_id": "rec.grasp.close581-20261201",
        "skill": "verification.verify_grasp",
        "version": "0.1.0",
        "binding": "binding.mock.piper6",
        "postconditions": ("grasp_width_consistent",),
        "expected": "succeeded",
    },
    {
        "record_id": "rec.insertion.side-seated-20261205",
        "skill": "verification.verify_insertion",
        "version": "0.2.0",
        "binding": "binding.mock.piper6",
        "postconditions": ("insertion_verdict_recorded",),
        "expected": "succeeded",
    },
    {
        "record_id": "rec.place.tray-failed-20261201",
        "skill": "manipulation.place",
        "version": "0.1.0",
        "binding": "binding.mock.piper6",
        "postconditions": ("object_released_at_target",),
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


def _run_skill(skills: Path, case: dict) -> dict:
    record = skills / "replay" / "records" / f"{case['record_id']}.yaml"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(skills / "src")
    command = [
        sys.executable,
        "-m",
        "jcheng_skills",
        "test-provider",
        "--root",
        str(skills),
        "--skill",
        case["skill"],
        "--binding",
        case["binding"],
        "--provider",
        "replay.recorded",
        "--record",
        str(record),
        "--json",
    ]
    completed = subprocess.run(
        command, cwd=skills, env=env, capture_output=True, text=True, timeout=60
    )
    if completed.returncode != 0:
        raise SystemExit(
            f"skills CLI failed for {case['record_id']}: {completed.stderr.strip()}"
        )
    return json.loads(completed.stdout)


def _postcondition_status(recorded_status: str) -> str:
    return {
        "succeeded": "verified",
        "failed": "not_verified",
        "unknown": "unknown",
        "rejected": "not_verified",
        "cancelled": "unknown",
        "simulated_success": "simulated",
    }[recorded_status]


def _consumer_documents(
    case: dict, result: dict, manifest: dict, record_sha: str, run_id: str
) -> tuple[dict, dict, dict]:
    """Map the skills replay result to the candidate consumer contract shape.

    The skills replay result sets top-level ``physical`` to the recorded value;
    the candidate contract requires a replay to be ``not_assessed`` and keeps
    the recorded value in the replay block. The mapping is explicit here and is
    a finding for the contract review, not a silently accepted difference.
    """

    recorded_at = manifest["recorded_at"]
    catalog_entry = {
        "id": case["skill"],
        "version": case["version"],
        "binding_id": case["binding"],
        "binding_hash": "sha256:" + "0" * 64,
        "profile_id": "mock.embodiment.piper6",
        "profile_version": "0.1.0",
        "provider": {
            "id": "replay.recorded",
            "version": "0.1.0",
            "kind": "replay",
            "evidence_class": "replay",
        },
        "claim_scope": "historical",
        "required_postconditions": list(case["postconditions"]),
        "record": {
            "record_id": case["record_id"],
            "record_sha256": record_sha,
            "dataset_id": manifest["dataset_id"] if "dataset_id" in manifest else "gen1.replay.20261206",
            "profile_id": "mock.embodiment.piper6",
            "profile_version": "0.1.0",
            "recorded_status": manifest["recorded_status"]
            if "recorded_status" in manifest
            else result["replay"]["recorded_status"],
            "recorded_execution": result["replay"]["recorded_execution"],
            "recorded_physical": result["replay"]["recorded_physical"],
            "recorded_failure": result["replay"]["recorded_failure"],
            "source_repo": result["replay"]["source_repo"],
            "source_commit": result["replay"]["source_commit"],
            "source_path": result["replay"]["source_path"],
            "note": "SGC offline E2E replay; not a new execution.",
        },
    }
    invocation = {
        "schema_version": "jcheng.skill-consumer.v1",
        "document_type": "invocation",
        "invocation_id": f"e2e-{case['record_id']}",
        "run_id": run_id,
        "idempotency_key": f"e2e-{case['record_id']}",
        "skill": {"id": case["skill"], "version": case["version"]},
        "binding": {
            "id": case["binding"],
            "profile_id": "mock.embodiment.piper6",
            "profile_version": "0.1.0",
            "content_hash": "sha256:" + "0" * 64,
        },
        "provider": {
            "id": "replay.recorded",
            "version": "0.1.0",
            "kind": "replay",
            "evidence_class": "replay",
        },
        "observation": {
            "source": "jcheng-skills replay record",
            "source_stamp": 0.0,
            "received_stamp": 1.0,
            "generation": 1,
            "valid": True,
            "max_age_ms": 1000,
        },
        "inputs": {
            "replay_record": {"type": "text", "unit": "text", "value": case["record_id"]}
        },
        "timeout_ms": 5000,
        "cancellation": {"supported": False, "requested": False},
        "execution_context": {"run_id": run_id, "evidence_class": "replay"},
    }
    postcondition_status = _postcondition_status(result["replay"]["recorded_status"])
    consumer_result = {
        "schema_version": "jcheng.skill-consumer.v1",
        "document_type": "result",
        "invocation_id": invocation["invocation_id"],
        "run_id": run_id,
        "skill": {"id": case["skill"], "version": case["version"]},
        "binding": invocation["binding"],
        "provider": invocation["provider"],
        "claim_scope": "historical",
        "status": "replayed",
        "execution": "not_attempted",
        "physical": "not_assessed",
        "postcondition_results": [
            {
                "id": postcondition,
                "status": postcondition_status,
                "evidence": {
                    "class": "replay",
                    "simulated": False,
                    "source": result["replay"]["source_repo"],
                    "note": result["replay"]["note"],
                },
            }
            for postcondition in case["postconditions"]
        ],
        "failure": None,
        "outputs": result.get("outputs", {}),
        "evidence": {
            "class": "replay",
            "simulated": False,
            "source": "jcheng-skills replay.recorded",
            "note": "SGC offline E2E; historical replay only.",
        },
        "replay": {
            "record_id": case["record_id"],
            "record_sha256": record_sha,
            "dataset_id": "gen1.replay.20261206",
            "source_repo": result["replay"]["source_repo"],
            "source_commit": result["replay"]["source_commit"],
            "source_path": result["replay"]["source_path"],
            "recorded_status": result["replay"]["recorded_status"],
            "recorded_execution": result["replay"]["recorded_execution"],
            "recorded_physical": result["replay"]["recorded_physical"],
            "recorded_failure": result["replay"]["recorded_failure"],
            "note": "SGC offline E2E; not a new execution.",
        },
        "auto_retry": False,
        "manual_recovery_required": False,
        "reason": "historical replay; not a new execution",
    }
    return catalog_entry, invocation, consumer_result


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
    from jcheng_applications.skill_consumer import CatalogSkillConsumer

    manifest = _manifest(skills)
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
        record_path = skills / entry["path"]
        result = _run_skill(skills, case)
        catalog_entry, invocation, consumer_result = _consumer_documents(
            case, result, entry, entry["sha256"], run_id
        )
        consumer = CatalogSkillConsumer(
            {"contract_version": "1.0.0", "skills": [catalog_entry]}
        )
        resolved = consumer.resolve(case["skill"], case["version"], case["binding"])
        verdict = consumer.validate_result(invocation, consumer_result, resolved)
        match = (
            entry["recorded_status"] if "recorded_status" in entry else result["replay"]["recorded_status"]
        ) == case["expected"]
        samples.append(
            {
                "sample_id": f"sgc-e2e-{case['record_id']}",
                "trial": run_id,
                "classification_match": bool(match and verdict.accepted),
                "skill": case["skill"],
                "skill_version": case["version"],
                "binding": case["binding"],
                "record_id": case["record_id"],
                "record_sha256": entry["sha256"],
                "recorded_status": result["replay"]["recorded_status"],
                "expected_status": case["expected"],
                "consumer_accepted": verdict.accepted,
                "consumer_checks": list(verdict.checks),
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
