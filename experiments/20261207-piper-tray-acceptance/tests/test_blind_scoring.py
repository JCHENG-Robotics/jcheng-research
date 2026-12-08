"""Regression tests for the partition-aware tray scorer.

These tests use synthetic trial dictionaries only. They verify code branches,
not physical performance.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_evaluator as evaluator  # noqa: E402


def trial(
    trial_id: str,
    *,
    partition: str = "blind_real",
    group: str | None = None,
    prediction: str = "seated",
    observation_status: str = "valid",
    split: str | None = None,
    skill_only: str | None = None,
) -> dict:
    return {
        "trial_id": trial_id,
        "partition": partition,
        "group": group or partition,
        "split": split or partition,
        "real_trial": partition in {"blind_real", "blind_real_pilot", "regression", "historical"},
        "observation_status": observation_status,
        "observation_count": 1,
        "prediction": prediction,
        "validator_verdict": None,
        "skill_only_prediction": skill_only,
        "vertical_assessed": True,
        "vertical_pass": True,
        "lateral_assessed": True,
        "lateral_pass": True,
        "lateral_dy_mm": 0.0,
        "lateral_tolerance_mm": 3.0,
        "unknown_reasons": [],
        "capture_time_utc": None,
        "capture_time_source": None,
        "clock_domain": "test",
        "clock_comparable": True,
        "observation_age_ms": 100,
        "link_status": "linked",
        "freshness": "fresh",
        "evidence_paths": [],
    }


def ref(label: str, *, scored: bool = True, independent: bool = True, stratum: str | None = None) -> dict:
    return {
        "label": label,
        "scored": scored,
        "independent": independent,
        "stratum": stratum,
        "source": "test fixture",
    }


def score(trials, refs, rejected=()):
    return evaluator.score_trials(trials, refs, rejected)


def test_positive_makes_recall_computable() -> None:
    trials = [
        trial("blind-seated-1", prediction="seated"),
        trial("blind-not-seated-1", prediction="not_seated"),
    ]
    refs = {
        "blind-seated-1": ref("seated", stratum="seated"),
        "blind-not-seated-1": ref("not_seated", stratum="offset_left"),
    }
    _, summary, _ = score(trials, refs)
    performance = summary["blind_real"]["performance"]
    assert performance["seated_recall"]["rate"] == 1.0
    assert performance["seated_recall"]["status"] == "estimated"
    assert performance["false_positive_rate"]["rate"] == 0.0
    assert summary["sample_readiness"]["met"] is False


def test_readiness_flips_at_quota() -> None:
    trials = []
    refs = {}
    for index in range(20):
        trial_id = f"seated-{index}"
        trials.append(trial(trial_id, prediction="seated"))
        refs[trial_id] = ref("seated", stratum="seated")
    for index in range(20):
        trial_id = f"not-seated-{index}"
        trials.append(trial(trial_id, prediction="not_seated"))
        refs[trial_id] = ref("not_seated", stratum="offset_left")
    for index in range(10):
        trial_id = f"invalid-{index}"
        trials.append(trial(trial_id, prediction="unknown", observation_status="missing"))
        refs[trial_id] = ref("unknown", scored=False)
    _, summary, _ = score(trials, refs)
    readiness = summary["sample_readiness"]
    assert readiness["reference_ready_unique_trials"] == {
        "seated": 20,
        "not_seated": 20,
        "invalid": 10,
    }
    assert readiness["met"] is True

    _, short, _ = score(trials[1:], refs)
    assert short["sample_readiness"]["met"] is False
    assert short["sample_readiness"]["gap"]["seated"] == 1


def test_regression_and_synthetic_do_not_count_as_blind_real() -> None:
    trials = [
        trial("reg-1", partition="regression", group="linked_place", prediction="not_seated"),
        trial("reg-2", partition="regression", group="linked_place", prediction="not_seated"),
        trial(
            "synth-1",
            partition="synthetic_branch",
            group="synthetic_branch",
            prediction="seated",
        ),
    ]
    refs = {
        "reg-1": ref("not_seated"),
        "reg-2": ref("not_seated"),
        "synth-1": ref("seated", scored=False),
    }
    _, summary, _ = score(trials, refs)
    assert summary["sample_readiness"]["reference_ready_unique_trials"] == {
        "seated": 0,
        "not_seated": 0,
        "invalid": 0,
    }
    assert summary["sample_readiness"]["met"] is False
    assert summary["regression"]["scoreable"] == 2
    assert summary["synthetic"]["branch"]["outcomes"] == {"branch_match": 1}


def test_rejected_real_invalid_is_preserved() -> None:
    rejected = [
        {
            "trial_id": "rejected-real-1",
            "partition": "blind_real",
            "group": "blind_real",
            "real_trial": True,
            "reason": "missing_raw_file",
            "evidence_paths": ["evidence/trial-1/session.json"],
            "reference_label": "not_seated",
        }
    ]
    refs = {
        "rejected-real-1": ref("not_seated", stratum="invalid"),
    }
    _, summary, sampling = score([], refs, rejected)
    assert summary["sample_readiness"]["reference_ready_unique_trials"]["invalid"] == 1
    assert summary["sample_readiness"]["met"] is False
    case = next(item for item in sampling["cases"] if item["trial_id"] == "rejected-real-1")
    assert case["outcome"] == "invalid_rejected"
    assert case["observation_status"] == "rejected"
    assert sampling["real_invalid_observations"][0]["trial_id"] == "rejected-real-1"


def test_duplicate_trial_counts_once() -> None:
    rows = [
        {
            "trial_id": "dup-1",
            "split": "blind_real",
            "group": "blind_real",
            "prediction": "seated",
            "observation_status": "valid",
            "real_trial": True,
            "validator": {},
        },
        {
            "trial_id": "dup-1",
            "split": "blind_real",
            "group": "blind_real",
            "prediction": "seated",
            "observation_status": "valid",
            "real_trial": True,
            "validator": {},
        },
    ]
    trials = evaluator.aggregate_trials(rows)
    assert len(trials) == 1
    assert trials[0]["observation_count"] == 2
    _, summary, _ = score(trials, {"dup-1": ref("seated")})
    assert summary["sample_readiness"]["reference_ready_unique_trials"]["seated"] == 1


def test_cross_partition_trial_is_quarantined() -> None:
    rows = [
        {
            "trial_id": "cross-1",
            "split": "regression",
            "group": "linked_place",
            "prediction": "not_seated",
            "observation_status": "valid",
            "real_trial": True,
            "validator": {"skill_only_prediction": "seated"},
        },
        {
            "trial_id": "cross-1",
            "split": "blind_real",
            "group": "blind_real",
            "prediction": "not_seated",
            "observation_status": "valid",
            "real_trial": True,
            "validator": {"skill_only_prediction": "seated"},
        },
    ]
    trials = evaluator.aggregate_trials(rows)
    assert trials[0]["partition"] == "quarantined"
    _, summary, _ = score(trials, {"cross-1": ref("not_seated")})
    assert summary["sample_readiness"]["reference_ready_unique_trials"]["not_seated"] == 0
    assert summary["partition_counts"].get("quarantined") == 1


def test_rejected_duplicate_counts_once() -> None:
    rejected = [
        {
            "trial_id": "rej-dup",
            "partition": "blind_real",
            "real_trial": True,
            "reason": "missing_raw_file",
            "evidence_paths": ["evidence/a"],
        },
        {
            "trial_id": "rej-dup",
            "partition": "blind_real",
            "real_trial": True,
            "reason": "stale_observation",
            "evidence_paths": ["evidence/a"],
        },
    ]
    _, summary, sampling = score([], {}, rejected)
    assert summary["sample_readiness"]["reference_ready_unique_trials"]["invalid"] == 1
    assert len([item for item in sampling["cases"] if item["trial_id"] == "rej-dup"]) == 1
