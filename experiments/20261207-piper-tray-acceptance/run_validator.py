#!/usr/bin/env python3
"""Offline validator for PiPER X tray insertion (single station).

Reads ONLY the observation manifest (data/observations.jsonl) and the known
trial IDs. It never reads data/references.json. The reference labels are read
by run_evaluator.py after predictions are frozen.

Reused components:
  * jcheng-perception scripts/side_slot_check.py (side-contour drop)
  * jcheng-skills verification.verify_insertion@0.2.0 (depth / side_contour)
  * the operator-side side_depth.py, used only to recompute the raw D435i
    depth series for the 12-06 trials; its archived measure.json is a
    consistency check, not the verdict source.

The validator adds one declared experiment rule: a lateral gate
(|dy| <= 3 mm, the side_depth.compare criterion). verify_insertion reports
lateral_assessed=false, so without this gate a 6-7 mm lateral offset would be
called seated from the vertical depth alone.

Outputs: data/predictions.jsonl, data/validator-summary.json.
Exit 0 when every observation was processed; 1 on a manifest or input error.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

HERE = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), sort_keys=True, ensure_ascii=False) + "\n")


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def resolve(workspace: Path, relative: str | None) -> Path | None:
    return None if not relative else workspace / relative


def repo_head(path: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        return completed.stdout.strip()
    except Exception:
        return "unavailable"


def epoch_seconds(stamp: str | None) -> float:
    if not stamp:
        return 0.0
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def load_side_depth(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location("tray_side_depth", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load side_depth.py: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_side_slot_check(
    workspace: Path, perception_root: Path, image: Path, reference: Path
) -> dict[str, Any]:
    script = perception_root / "scripts" / "side_slot_check.py"
    if not script.exists():
        raise SystemExit(f"side_slot_check.py not found: {script}")
    completed = subprocess.run(
        [sys.executable, str(script), "--image", str(image), "--reference", str(reference)],
        cwd=str(workspace),
        capture_output=True,
        text=True,
        timeout=30,
    )
    text = completed.stdout + completed.stderr
    drop_match = re.search(r"drop (\d+) px", text)
    drop = int(drop_match.group(1)) if drop_match else None
    empty = "FAIL  empty" in text
    seated = "SEATED: True" in text
    # Keep the diagnostic text but strip the operator's absolute workspace.
    stdout = completed.stdout.replace(str(workspace), "<workspace>")
    stderr = completed.stderr.replace(str(workspace), "<workspace>")
    return {
        "exit_code": completed.returncode,
        "stdout": stdout.strip(),
        "stderr": stderr.strip(),
        "drop_px": 0 if empty else drop,
        "seated": bool(seated),
        "empty": bool(empty),
    }


def invoke_verify_insertion(
    consumer: Any,
    *,
    trial_id: str,
    mode: str,
    inputs: Mapping[str, Any],
    observation: Mapping[str, Any],
) -> dict[str, Any]:
    slug = re.sub(r"[^a-z0-9_.-]", "-", trial_id.lower())[:40]
    document = {
        "schema_version": "jcheng.skill.invocation.v1",
        "invocation_id": f"tray.{slug}.{mode}",
        "skill": {"id": "verification.verify_insertion", "version": "0.2.0"},
        "binding": "binding.mock.piper6",
        "observation": dict(observation),
        "inputs": dict(inputs),
    }
    try:
        result = consumer.invoke_skill(
            "verification.verify_insertion",
            "0.2.0",
            "binding.mock.piper6",
            document,
        )
        return {
            "status": result.get("status"),
            "physical": result.get("physical"),
            "verdict": (result.get("outputs") or {}).get("verdict"),
            "outputs": result.get("outputs"),
            "failure": result.get("failure"),
            "reason": result.get("reason"),
            "invocation": document,
        }
    except Exception as error:  # consumer/skill contract errors fail closed
        return {
            "status": "error",
            "physical": "unknown",
            "verdict": "unknown",
            "outputs": {},
            "failure": {"code": "validator_skill_error", "message": f"{type(error).__name__}: {error}"},
            "reason": "the skill consumer or provider rejected the invocation",
            "invocation": document,
        }


def map_skill_verdict(verdict: str | None) -> str:
    if verdict == "seated":
        return "seated"
    if verdict in {"rim_blocked", "empty", "partial_insertion"}:
        return "not_seated"
    return "unknown"


def vertical_from_skill(verdict: str | None) -> bool | None:
    """True = vertical pass, False = clear vertical failure, None = unassessed."""
    if verdict == "seated":
        return True
    if verdict in {"rim_blocked", "empty", "partial_insertion"}:
        return False
    return None


def decide(vertical_pass: bool | None, lateral_pass: bool | None) -> tuple[str, str]:
    """Acceptance decision.

    seated only when both axes are assessed and pass. Any clear failure on an
    assessed axis is not_seated. One axis passing while the other is
    unassessed is UNKNOWN. Both unassessed is UNKNOWN.
    """

    if vertical_pass is False or lateral_pass is False:
        failed = []
        if vertical_pass is False:
            failed.append("vertical")
        if lateral_pass is False:
            failed.append("lateral")
        return "not_seated", "clear_failure:" + "+".join(failed)
    if vertical_pass is True and lateral_pass is True:
        return "seated", "both_axes_pass"
    missing = []
    if vertical_pass is None:
        missing.append("vertical")
    if lateral_pass is None:
        missing.append("lateral")
    return "unknown", "unassessed:" + "+".join(missing)


def check_common(row: Mapping[str, Any], workspace: Path, known: set[str]) -> list[str]:
    reasons: list[str] = []
    trial = str(row.get("trial_id"))
    group = row.get("group")
    # Static calibration frames are deliberately not trials; they are scored
    # separately as a development check and must not require a trial link.
    if group not in {"dev_calibration", "not_applicable", "invalid_observation"}:
        if row.get("link_status") != "linked":
            reasons.append("unlinkable_trial")
        if trial not in known:
            reasons.append("unlinkable_trial")

    # A missing age is kept missing; it is not replaced by a default. The
    # static calibration frames have no real observation age and are exempt.
    if group not in {"dev_calibration", "not_applicable", "invalid_observation", "missing_observation"}:
        if row.get("age_ms") is None:
            reasons.append("observation_age_missing")
    if group not in {"dev_calibration", "not_applicable", "missing_observation"}:
        if not row.get("clock_domain"):
            reasons.append("clock_missing")
        if row.get("clock_comparable") is False:
            reasons.append("clock_incomparable")

    if row.get("freshness") == "stale":
        reasons.append("stale_observation")
    age = row.get("age_ms")
    max_age = row.get("max_age_ms")
    if age is not None and max_age is not None and int(age) > int(max_age):
        reasons.append("stale_observation")

    paths = list(row.get("raw_paths") or [])
    hashes = list(row.get("raw_sha256") or [])
    if len(paths) != len(hashes):
        reasons.append("raw_hash_count_mismatch")
    else:
        for relative, expected in zip(paths, hashes):
            path = resolve(workspace, relative)
            if path is None or not path.exists():
                reasons.append("missing_image")
                break
            if not expected:
                reasons.append("raw_hash_missing")
                break
            if sha256_file(path) != expected:
                reasons.append("raw_hash_mismatch")
                break

    calibration = resolve(workspace, row.get("calibration_path"))
    expected_cal = row.get("calibration_sha256")
    if calibration is not None:
        if not calibration.exists():
            reasons.append("calibration_missing")
        elif expected_cal and sha256_file(calibration) != expected_cal:
            reasons.append("calibration_mismatch")
    return sorted(set(reasons))


def predict_side_depth(
    row: Mapping[str, Any],
    workspace: Path,
    side_depth: Any,
    consumer: Any,
    lateral_tolerance_mm: float,
) -> dict[str, Any]:
    calibration = resolve(workspace, row["calibration_path"])
    reference = json.loads(calibration.read_text(encoding="utf-8"))
    raw = [resolve(workspace, item) for item in row["raw_paths"]]
    depths = [side_depth.load_depth(path) for path in raw]
    measured = side_depth.measure_series(depths)
    compare = side_depth.compare(measured, reference)

    archived = {}
    measurement_path = resolve(workspace, row.get("measurement_path"))
    if measurement_path is not None and measurement_path.exists():
        archived = json.loads(measurement_path.read_text(encoding="utf-8"))

    sanity = {}
    if archived:
        for key in ("bottom_mm", "front_z_mm", "centre_x_mm", "width_mm"):
            if key in archived:
                sanity[key] = round(float(measured[key]) - float(archived[key]), 2)
    quality_reasons = []
    if int(measured.get("frames", 0)) < int(row.get("quality", {}).get("min_frames", 4)):
        quality_reasons.append("too_few_frames")
    if float(measured.get("bottom_sigma_mm", 99)) > float(
        row.get("quality", {}).get("bottom_sigma_max_mm", 1.0)
    ):
        quality_reasons.append("noisy_bottom")
    if any(abs(value) > 2.0 for value in sanity.values()):
        quality_reasons.append("recompute_mismatch")

    age_ms = row.get("age_ms")
    observation = {
        "source": "jcheng-perception side-depth measurement",
        "stamp_s": epoch_seconds(row.get("capture_time_utc")),
        # The acceptance gate refuses a missing age before this function is
        # reached. This value is only the skill's freshness field.
        "age_ms": int(age_ms if age_ms is not None else 0),
        "valid": True,
    }
    inputs = {
        "verification_mode": {"type": "enum", "unit": "enum", "value": "depth"},
        "measurement_source": {"type": "enum", "unit": "enum", "value": "side_view"},
        "measured_depth_m": {
            "type": "scalar",
            "unit": "m",
            "value": float(measured["bottom_mm"]) / 1000.0,
        },
        "expected_depth_m": {
            "type": "scalar",
            "unit": "m",
            "value": float(reference["bottom_mm"]) / 1000.0,
        },
        "tolerance_m": {"type": "scalar", "unit": "m", "value": 0.001},
    }
    skill = invoke_verify_insertion(
        consumer,
        trial_id=str(row["trial_id"]),
        mode="depth",
        inputs=inputs,
        observation=observation,
    )
    vertical_pass = vertical_from_skill(skill.get("verdict"))
    lateral_assessed = bool(row.get("lateral_assessed", True))
    lateral_pass = (
        abs(float(compare["dy_mm"])) <= lateral_tolerance_mm
        if lateral_assessed
        else None
    )
    prediction, decision_reason = decide(vertical_pass, lateral_pass)
    if quality_reasons:
        prediction = "unknown"
        decision_reason = ",".join(quality_reasons)
    return {
        "prediction": prediction,
        "decision_reason": decision_reason,
        "skill_only_prediction": map_skill_verdict(skill.get("verdict")),
        "vertical_assessed": vertical_pass is not None,
        "vertical_pass": vertical_pass,
        "vertical_skill_verdict": skill.get("verdict"),
        "lateral_assessed": lateral_assessed,
        "lateral_pass": lateral_pass,
        "skill": skill,
        "side_depth_measured": measured,
        "side_depth_compare": {key: value for key, value in compare.items() if key != "seated"},
        "archived_measurement_delta_mm": sanity,
        "lateral_dy_mm": float(compare["dy_mm"]),
        "lateral_tolerance_mm": lateral_tolerance_mm,
        "lateral_ok": lateral_pass,
        "quality_reasons": quality_reasons,
        "observation_age_ms": age_ms,
        "observation_age_present": age_ms is not None,
        "calibration_sha256": sha256_file(calibration),
        "raw_sha256": [sha256_file(path) for path in raw],
    }


def predict_side_contour(
    row: Mapping[str, Any],
    workspace: Path,
    perception_root: Path,
    consumer: Any,
    seated_min: float,
    empty_max: float,
) -> dict[str, Any]:
    image = resolve(workspace, row["raw_paths"][0])
    reference = resolve(workspace, row["calibration_path"])
    check = run_side_slot_check(workspace, perception_root, image, reference)
    age_ms = row.get("age_ms")
    observation = {
        "source": "jcheng-perception side-view measurement",
        "stamp_s": epoch_seconds(row.get("capture_time_utc")),
        # Calibration frames have no real observation age; the value is a
        # development-only skill input and is recorded as missing.
        "age_ms": int(age_ms if age_ms is not None else 0),
        "valid": True,
    }
    inputs = {
        "verification_mode": {"type": "enum", "unit": "enum", "value": "side_contour"},
        "measurement_source": {"type": "enum", "unit": "enum", "value": "side_view"},
        "contour_drop_px": {
            "type": "scalar",
            "unit": "count",
            "value": float(check["drop_px"] or 0),
        },
        "seated_min_drop_px": {"type": "scalar", "unit": "count", "value": seated_min},
        "empty_max_drop_px": {"type": "scalar", "unit": "count", "value": empty_max},
        "band_calibration": {"type": "enum", "unit": "enum", "value": "labelled"},
    }
    skill = invoke_verify_insertion(
        consumer,
        trial_id=str(row["trial_id"]),
        mode="contour",
        inputs=inputs,
        observation=observation,
    )
    vertical_pass = vertical_from_skill(skill.get("verdict"))
    # The contour path has no lateral estimator; it must not call a vertical
    # pass "seated" by itself.
    prediction, decision_reason = decide(vertical_pass, None)
    return {
        "prediction": prediction,
        "decision_reason": decision_reason,
        "skill_only_prediction": map_skill_verdict(skill.get("verdict")),
        "vertical_assessed": vertical_pass is not None,
        "vertical_pass": vertical_pass,
        "vertical_skill_verdict": skill.get("verdict"),
        "lateral_assessed": False,
        "lateral_pass": None,
        "skill": skill,
        "side_slot_check": check,
        "lateral_dy_mm": None,
        "lateral_tolerance_mm": None,
        "lateral_ok": None,
        "quality_reasons": [],
        "observation_age_ms": age_ms,
        "observation_age_present": age_ms is not None,
        "calibration_sha256": sha256_file(reference),
        "raw_sha256": [sha256_file(image)],
    }


def predict_synthetic_depth(
    row: Mapping[str, Any],
    consumer: Any,
    lateral_tolerance_mm: float,
) -> dict[str, Any]:
    """Synthetic branch-only case; never a physical observation."""

    values = row.get("synthetic_values") or {}
    vertical = str(values.get("vertical", "unassessed"))
    lateral = str(values.get("lateral", "unassessed"))
    measured = float(values.get("measured_depth_m", 0.00446))
    expected = float(values.get("expected_depth_m", 0.00446))
    tolerance = float(values.get("depth_tolerance_m", 0.001))
    dy = values.get("dy_mm")
    tolerance_mm = float(values.get("lateral_tolerance_mm", lateral_tolerance_mm))

    skill = None
    if vertical in {"pass", "fail"}:
        observation = {
            "source": "synthetic branch fixture",
            "stamp_s": 0.0,
            "age_ms": 0,
            "valid": True,
        }
        inputs = {
            "verification_mode": {"type": "enum", "unit": "enum", "value": "depth"},
            "measurement_source": {"type": "enum", "unit": "enum", "value": "side_view"},
            "measured_depth_m": {"type": "scalar", "unit": "m", "value": measured},
            "expected_depth_m": {"type": "scalar", "unit": "m", "value": expected},
            "tolerance_m": {"type": "scalar", "unit": "m", "value": tolerance},
        }
        skill = invoke_verify_insertion(
            consumer,
            trial_id=str(row["trial_id"]),
            mode="synthetic",
            inputs=inputs,
            observation=observation,
        )
        vertical_pass = vertical_from_skill(skill.get("verdict"))
    else:
        vertical_pass = None

    if lateral == "pass":
        lateral_pass = True
    elif lateral == "fail":
        lateral_pass = False
    else:
        lateral_pass = None
    prediction, decision_reason = decide(vertical_pass, lateral_pass)
    return {
        "prediction": prediction,
        "decision_reason": decision_reason,
        "skill_only_prediction": (
            map_skill_verdict(skill.get("verdict")) if skill else None
        ),
        "vertical_assessed": vertical_pass is not None,
        "vertical_pass": vertical_pass,
        "vertical_skill_verdict": skill.get("verdict") if skill else None,
        "lateral_assessed": lateral_pass is not None,
        "lateral_pass": lateral_pass,
        "skill": skill,
        "synthetic": True,
        "synthetic_values": values,
        "lateral_dy_mm": dy,
        "lateral_tolerance_mm": tolerance_mm,
        "lateral_ok": lateral_pass,
        "quality_reasons": [],
        "observation_age_ms": 0,
        "observation_age_present": True,
        "calibration_sha256": None,
        "raw_sha256": [],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-root", required=True, type=Path)
    parser.add_argument("--perception-root", required=True, type=Path)
    parser.add_argument("--skills-root", required=True, type=Path)
    parser.add_argument(
        "--side-depth-script",
        type=Path,
        default=None,
        help="operator-side side_depth.py used only to recompute raw depth series",
    )
    parser.add_argument("--observations", type=Path, default=HERE / "data/observations.jsonl")
    parser.add_argument("--known-trials", type=Path, default=HERE / "data/known-trials.json")
    parser.add_argument("--out", type=Path, default=HERE / "data")
    parser.add_argument("--lateral-tolerance-mm", type=float, default=3.0)
    parser.add_argument("--seated-min-drop-px", type=float, default=54.0)
    parser.add_argument("--empty-max-drop-px", type=float, default=15.0)
    args = parser.parse_args(argv)

    workspace = args.workspace_root.resolve()
    perception = args.perception_root.resolve()
    skills = args.skills_root.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    side_depth_path = (
        args.side_depth_script.resolve()
        if args.side_depth_script
        else workspace / "ckw_labpick/system/deploy/piper-cell/lab_scripts/side_depth.py"
    )
    side_depth = load_side_depth(side_depth_path)

    sys.path.insert(0, str(skills / "src"))
    from jcheng_skills.consumer import SkillConsumer  # noqa: E402

    consumer = SkillConsumer(skills, provider_id="traditional.geometric")
    known = {item["trial_id"] for item in json.loads(args.known_trials.read_text(encoding="utf-8"))["trials"]}
    rows = load_jsonl(args.observations)

    predictions = []
    for row in rows:
        group = row["group"]
        trial = str(row["trial_id"])
        common_reasons = check_common(row, workspace, known)
        result: dict[str, Any] = {
            "trial_id": trial,
            "session_id": row.get("session_id"),
            "group": group,
            "split": row.get("split"),
            "real_trial": row.get("real_trial"),
            "observation_status": row.get("observation_status"),
            "evidence_paths": row.get("evidence_paths") or [],
            "execution_status": row.get("execution_status"),
            "observation_type": row.get("observation_type"),
            "capture_time_utc": row.get("capture_time_utc"),
            "capture_time_source": row.get("capture_time_source"),
            "clock_domain": row.get("clock_domain"),
            "clock_comparable": row.get("clock_comparable"),
            "observation_age_ms": row.get("age_ms"),
            "link_status": row.get("link_status"),
            "freshness": row.get("freshness"),
            "unknown_reasons": [],
            "validator": {},
        }
        if group == "not_applicable":
            result["prediction"] = "not_applicable"
            result["validator"] = {"prediction": "not_applicable", "reason": "no completed place"}
        elif group == "invalid_observation":
            result["prediction"] = "unknown"
            reason = row.get("invalid_reason") or "invalid_observation"
            reasons = sorted(set(common_reasons + [reason]))
            result["unknown_reasons"] = reasons
            result["validator"] = {"prediction": "unknown", "reason": ",".join(reasons)}
        elif group in {"missing_observation"}:
            reason = (
                "missing_post_observation"
                if row.get("observation_type") == "none"
                else "missing_side_observation"
            )
            result["prediction"] = "unknown"
            result["unknown_reasons"] = sorted(set(common_reasons + [reason]))
            result["validator"] = {"prediction": "unknown", "reason": reason}
        else:
            if common_reasons:
                result["prediction"] = "unknown"
                result["unknown_reasons"] = common_reasons
                result["validator"] = {"prediction": "unknown", "reason": ",".join(common_reasons)}
            elif row["observation_type"] == "side_depth_series":
                detail = predict_side_depth(row, workspace, side_depth, consumer, args.lateral_tolerance_mm)
                result["prediction"] = detail["prediction"]
                reasons = list(detail.get("quality_reasons") or [])
                if result["prediction"] == "unknown":
                    reasons.append(detail.get("decision_reason", "unknown"))
                result["unknown_reasons"] = sorted(set(reasons))
                result["validator"] = detail
            elif row["observation_type"] == "side_contour_image":
                detail = predict_side_contour(
                    row, workspace, perception, consumer, args.seated_min_drop_px, args.empty_max_drop_px
                )
                result["prediction"] = detail["prediction"]
                if result["prediction"] == "unknown":
                    result["unknown_reasons"] = [detail.get("decision_reason", "unknown")]
                result["validator"] = detail
            elif row["observation_type"] == "synthetic_depth":
                detail = predict_synthetic_depth(row, consumer, args.lateral_tolerance_mm)
                result["prediction"] = detail["prediction"]
                if result["prediction"] == "unknown":
                    result["unknown_reasons"] = [detail.get("decision_reason", "unknown")]
                result["validator"] = detail
            else:
                result["prediction"] = "unknown"
                result["unknown_reasons"] = ["unsupported_observation_type"]
                result["validator"] = {"prediction": "unknown", "reason": "unsupported_observation_type"}
        predictions.append(result)

    # A trial with two observations that disagree is a conflict, not a verdict.
    by_trial: dict[str, list[dict[str, Any]]] = {}
    for item in predictions:
        if item["group"] == "invalid_observation":
            by_trial.setdefault(item["trial_id"], []).append(item)
    for trial, items in by_trial.items():
        if len(items) > 1:
            for item in items:
                item["prediction"] = "unknown"
                item["unknown_reasons"] = sorted(set(item["unknown_reasons"] + ["conflicting_observations"]))
                item["validator"]["prediction"] = "unknown"
                item["validator"]["reason"] = "conflicting_observations"

    write_jsonl(out / "predictions.jsonl", predictions)
    summary = {
        "schema": "jcheng.research.tray.validator_summary.v1",
        "observations": len(predictions),
        "by_group": {},
        "prediction_counts": {},
        "skill_only_counts": {},
        "inputs": {
            "observations_sha256": sha256_file(args.observations),
            "known_trials_sha256": sha256_file(args.known_trials),
            "perception_head": repo_head(perception),
            "skills_head": repo_head(skills),
            "side_depth_sha256": sha256_file(side_depth_path),
        },
    }
    for item in predictions:
        summary["by_group"][item["group"]] = summary["by_group"].get(item["group"], 0) + 1
        summary["prediction_counts"][item["prediction"]] = (
            summary["prediction_counts"].get(item["prediction"], 0) + 1
        )
        skill_pred = item["validator"].get("skill_only_prediction")
        if skill_pred:
            summary["skill_only_counts"][skill_pred] = (
                summary["skill_only_counts"].get(skill_pred, 0) + 1
            )
    write_json(out / "validator-summary.json", summary)
    print(
        "validator: {n} observations; predictions {p}; skill-only {s}".format(
            n=len(predictions),
            p=summary["prediction_counts"],
            s=summary["skill_only_counts"],
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
