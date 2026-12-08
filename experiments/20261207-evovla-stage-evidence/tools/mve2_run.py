#!/usr/bin/env python3
"""MVE-2 offline end-to-end entry: collection record -> import -> B/S/T replay.

The entry reads the MVE-2 collection records, runs them through the same
`mve2_import.import_records` entry, and replays A/B/B+spatial/B+spatial+temporal
with the existing `replay.py` functions. It writes:

* `episodes.jsonl` — the converted replay records;
* `import_report.json` / `.md` — one audit row per input, with the trial class,
  formal eligibility, invalid reason and per-group verdicts; duplicate
  `episode_id` conflicts are retained in a separate section;
* `formal_replay_results.json` / `formal_summary.md` — only real trials with an
  independent label and a valid record;
* `constructed_replay_results.json` / `constructed_summary.md` — constructed
  records, reported separately;
* `denominators.json` / `denominators.md` — the exact input partition;
* `acceptance.json` / `.md` — the three constructed end-to-end cases;
* `mixed_acceptance.json` / `.md` — the mixed-input denominator acceptance.

Duplicate `episode_id` exits 3 after writing the audit outputs. A failed
acceptance exits 2. No device, DDS, camera or motion is used.

Usage:
    python3 tools/mve2_run.py \
        --input data/mve2_constructed.jsonl \
        --out-dir data/mve2_precollection_constructed
    python3 tools/mve2_run.py \
        --input data/mve2_mixed_fixture.jsonl \
        --out-dir data/mve2_mixed_run
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
EXPERIMENT = HERE.parents[1]
sys.path.insert(0, str(EXPERIMENT))
sys.path.insert(0, str(HERE.parent))

import mve2_import  # noqa: E402
import replay  # noqa: E402

GROUPS = ("A", "B", "spatial", "temporal")
DISPLAY = {
    "A": "A (command completion)",
    "B": "B (original single-point geometric)",
    "spatial": "B+spatial",
    "temporal": "B+spatial+temporal",
}

EXPECTED = {
    "mve2-constructed-stable-seated": {
        "status": "valid",
        "B": "success",
        "spatial": "success",
        "temporal": "success",
    },
    "mve2-constructed-missing-release": {
        "status": "invalid",
        "reason": "release_time_missing",
        "B": "success",
        "spatial": "success",
        "temporal": "unknown",
        "temporal_reason": "release_time_missing",
    },
    "mve2-constructed-rebound": {
        "status": "valid",
        "B": "success",
        "spatial": "success",
        "temporal": "failure",
        "temporal_reason": "rebound_in_window",
    },
}

MIXED_EXPECTED = {
    "inputs": 11,
    "valid": 4,
    "invalid": 5,
    "duplicates": 2,
    "assessable": 9,
    "not_assessable": 2,
    "formal_eligible": 2,
    "constructed": 1,
    "fixture": 1,
}


def _verdict(pair: tuple[str, str]) -> dict[str, str]:
    return {"label": pair[0], "reason": pair[1]}


def _candidate_only(record: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value for key, value in record.items() if key != "ground_truth"
    }


def _changed_by(b_label: str, s_label: str, t_label: str) -> str:
    changes = []
    if b_label != s_label:
        changes.append("spatial")
    if s_label != t_label:
        changes.append("temporal")
    return "+".join(changes) if changes else "none"


def _fmt_rate(rate: dict[str, Any]) -> str:
    if rate["denominator"] == 0:
        return "0/0 NOT_ESTIMABLE"
    return f"{rate['numerator']}/{rate['denominator']} ({rate['rate']:.1%})"


def _fmt_latency(latency: dict[str, Any]) -> str:
    p50 = "n/a" if latency["p50_ms"] is None else f"{latency['p50_ms']:.0f} ms"
    p95 = "n/a" if latency["p95_ms"] is None else f"{latency['p95_ms']:.0f} ms"
    return f"{p50} / {p95} (n={latency['n']}, missing={latency['missing']})"


def _trace(row: dict[str, Any]) -> str:
    timing = row["timing"]
    verdicts = row["verdicts"]
    timing_bits = [
        f"frame_span={timing['frame_span_ms']}ms",
        f"release_to_first={timing['release_to_first_ms']}ms",
        f"release_to_last={timing['release_to_last_ms']}ms",
        f"within_2s={timing['within_2s']}",
        "sources="
        + "/".join(
            [
                timing["release_time_source"],
                timing["side_time_source"],
                timing["top_time_source"],
            ]
        ),
    ]
    verdict_bits = [
        f"{name}={verdicts[name]['label']}({verdicts[name]['reason']})"
        for name in GROUPS
    ]
    return (
        f"status={row['status']}; reason={row['reason']}; "
        + "; ".join(timing_bits)
        + "; "
        + "; ".join(verdict_bits)
    )


def evaluate_rows(
    replay_records: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> None:
    for record, row in zip(replay_records, rows):
        if row["assessable"]:
            verdicts = {
                "A": replay.classify_a(record),
                "B": replay.classify_b(record),
                "spatial": replay.classify_spatial(record),
                "temporal": replay.classify_temporal(record),
            }
            cleaned = _candidate_only(record)
            cleaned_verdicts = {
                "A": replay.classify_a(cleaned),
                "B": replay.classify_b(cleaned),
                "spatial": replay.classify_spatial(cleaned),
                "temporal": replay.classify_temporal(cleaned),
            }
            candidate_only_check = all(
                verdicts[name][0] == cleaned_verdicts[name][0]
                for name in GROUPS
            )
        else:
            verdicts = {
                name: (
                    replay.UNKNOWN,
                    f"not_assessable:{row['reason'] or 'unknown'}",
                )
                for name in GROUPS
            }
            candidate_only_check = None

        row["verdicts"] = {name: _verdict(verdicts[name]) for name in GROUPS}
        row["candidate_only_check"] = (
            "pass"
            if candidate_only_check
            else ("not_run" if candidate_only_check is None else "FAIL")
        )
        row["changed_by"] = _changed_by(
            row["verdicts"]["B"]["label"],
            row["verdicts"]["spatial"]["label"],
            row["verdicts"]["temporal"]["label"],
        )
        row["trace"] = _trace(row)


def render_import_markdown(
    rows: list[dict[str, Any]],
    summary: dict[str, Any],
    conflicts: list[dict[str, Any]],
) -> str:
    lines = [
        "# MVE-2 import + replay",
        "",
        (
            f"Inputs: {summary['inputs']} · valid: {summary['valid']} · "
            f"invalid: {summary['invalid']} · duplicates: "
            f"{summary['duplicates']} · assessable: {summary['assessable']} · "
            f"not assessable: {summary['not_assessable']} · formal-eligible: "
            f"{summary['formal_eligible']} · constructed: "
            f"{summary['constructed']} · fixture: {summary['fixture']}"
        ),
        "",
        "| Episode | Source | Class | Status | Reason | Formal | GT | B | B+spatial | B+spatial+temporal | Changed by | Candidate-only | Frame span ms | Release→first ms | Release→last ms | Time source | Depth sequence |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---:|---:|---:|---|---|",
    ]
    for row in rows:
        timing = row["timing"]
        depth = row["depth_sequence"]
        verdicts = row["verdicts"]
        lines.append(
            f"| {row['episode_id']} | {row['source']} | {row['trial_class']} | "
            f"{row['status']} | {row['reason'] or ''} | "
            f"{row['formal_eligible']} | {row['ground_truth_label'] or ''} | "
            f"{verdicts['B']['label']} | {verdicts['spatial']['label']} | "
            f"{verdicts['temporal']['label']} "
            f"({verdicts['temporal']['reason']}) | {row['changed_by']} | "
            f"{row['candidate_only_check']} | {timing['frame_span_ms']} | "
            f"{timing['release_to_first_ms']} | {timing['release_to_last_ms']} | "
            f"{timing['release_time_source']} / {timing['side_time_source']} / "
            f"{timing['top_time_source']} | "
            f"{depth['source'] or ''} ({depth['value_count']}/{depth['frame_count']})"
            f"{'' if depth['valid'] else ' ' + str(depth['reason'])} |"
        )
    if conflicts:
        lines.append("")
        lines.append("## Duplicate episode_id conflicts")
        lines.append("")
        for conflict in conflicts:
            lines.append(
                f"- `{conflict['episode_id']}` at input indices "
                f"{conflict['input_indices']}: all records retained for audit "
                "and excluded from the denominators."
            )
    return "\n".join(lines) + "\n"


def render_group_summary(
    results: dict[str, Any], title: str, note: str
) -> str:
    counts = results["counts"]
    lines = [
        f"# {title}",
        "",
        (
            f"Records: {counts['total_records']} · assessable: "
            f"{counts['assessable']} · positive: {counts['positive']} · "
            f"negative: {counts['negative']} · unknown-GT: "
            f"{counts['unknown_ground_truth']} · independent-GT: "
            f"{counts['formal_independent']}. {note}"
        ),
        "",
        "| Group | False advance | Recall | Coverage | Negative coverage | Unknown | p50 / p95 latency |",
        "|---|---|---|---|---|---|---|",
    ]
    for name in ("A", "B", "spatial", "temporal"):
        item = results["classifiers"][name]
        lines.append(
            f"| {DISPLAY[name]} | {_fmt_rate(item['false_advance'])} | "
            f"{_fmt_rate(item['true_success_recall'])} | "
            f"{_fmt_rate(item['decision_coverage'])} | "
            f"{_fmt_rate(item['negative_decision_coverage'])} | "
            f"{_fmt_rate(item['unknown_rate'])} | "
            f"{_fmt_latency(item['latency'])} |"
        )
    lines.append("")
    lines.append(
        f"Spatial changes B: {results['change_counts']['historical_spatial_changes']}; "
        f"temporal changes B+spatial: "
        f"{results['change_counts']['historical_temporal_changes']}."
    )
    return "\n".join(lines) + "\n"


def acceptance_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    for row in rows:
        expected = EXPECTED.get(row["episode_id"])
        if expected is None:
            continue
        actual = {
            "status": row["status"],
            "reason": row["reason"],
            "B": row["verdicts"]["B"]["label"],
            "spatial": row["verdicts"]["spatial"]["label"],
            "temporal": row["verdicts"]["temporal"]["label"],
            "temporal_reason": row["verdicts"]["temporal"]["reason"],
        }
        checks = []
        for key, value in expected.items():
            checks.append(actual.get(key) == value)
        results.append(
            {
                "episode_id": row["episode_id"],
                "source": row["source"],
                "expected": expected,
                "actual": actual,
                "pass": all(checks),
            }
        )
    return results


def render_acceptance(results: list[dict[str, Any]]) -> str:
    lines = [
        "# MVE-2 end-to-end acceptance",
        "",
        "| Case | Source | Status | Validation reason | B | B+spatial | B+spatial+temporal | Temporal reason | Result |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in results:
        actual = row["actual"]
        lines.append(
            f"| {row['episode_id']} | {row['source']} | {actual['status']} | "
            f"{actual['reason'] or ''} | {actual['B']} | {actual['spatial']} | "
            f"{actual['temporal']} | {actual['temporal_reason']} | "
            f"{'PASS' if row['pass'] else 'FAIL'} |"
        )
    return "\n".join(lines) + "\n"


def mixed_acceptance_rows(
    rows: list[dict[str, Any]],
    summary: dict[str, Any],
    conflicts: list[dict[str, Any]],
    denominators: dict[str, Any],
    formal_results: dict[str, Any],
    constructed_results: dict[str, Any],
) -> list[dict[str, Any]]:
    actual = {
        **{key: summary[key] for key in MIXED_EXPECTED},
        "conflicts": len(conflicts),
        "formal_positives": denominators["formal"]["positives"],
        "formal_negatives": denominators["formal"]["negatives"],
        "formal_temporal_fa": formal_results["classifiers"]["temporal"][
            "false_advance"
        ],
        "formal_temporal_recall": formal_results["classifiers"]["temporal"][
            "true_success_recall"
        ],
        "constructed_temporal_recall": constructed_results["classifiers"][
            "temporal"
        ]["true_success_recall"],
        "invalid_temporal_success": sum(
            1
            for row in rows
            if row["status"] == "invalid"
            and row["verdicts"]["temporal"]["label"] == "success"
        ),
        "conversion_fixture_valid": sum(
            1
            for row in rows
            if row["episode_id"] == "mixed-cross-domain-with-conversion"
            and row["status"] == "valid"
        ),
        "conversion_fixture_temporal_success": sum(
            1
            for row in rows
            if row["episode_id"] == "mixed-cross-domain-with-conversion"
            and row["verdicts"]["temporal"]["label"] == "success"
        ),
        "conversion_fixture_conversions": sum(
            len(row["time_conversions"])
            for row in rows
            if row["episode_id"] == "mixed-cross-domain-with-conversion"
        ),
    }
    checks = [
        ("inputs", actual["inputs"], MIXED_EXPECTED["inputs"]),
        ("valid", actual["valid"], MIXED_EXPECTED["valid"]),
        ("invalid", actual["invalid"], MIXED_EXPECTED["invalid"]),
        ("duplicates", actual["duplicates"], MIXED_EXPECTED["duplicates"]),
        ("assessable", actual["assessable"], MIXED_EXPECTED["assessable"]),
        (
            "not_assessable",
            actual["not_assessable"],
            MIXED_EXPECTED["not_assessable"],
        ),
        (
            "formal_eligible",
            actual["formal_eligible"],
            MIXED_EXPECTED["formal_eligible"],
        ),
        ("constructed", actual["constructed"], MIXED_EXPECTED["constructed"]),
        ("fixture", actual["fixture"], MIXED_EXPECTED["fixture"]),
        ("conflicts", actual["conflicts"], 1),
        ("formal_positives", actual["formal_positives"], 1),
        ("formal_negatives", actual["formal_negatives"], 1),
        (
            "formal_temporal_fa",
            (
                actual["formal_temporal_fa"]["numerator"],
                actual["formal_temporal_fa"]["denominator"],
            ),
            (0, 1),
        ),
        (
            "formal_temporal_recall",
            (
                actual["formal_temporal_recall"]["numerator"],
                actual["formal_temporal_recall"]["denominator"],
            ),
            (1, 1),
        ),
        (
            "constructed_temporal_recall",
            (
                actual["constructed_temporal_recall"]["numerator"],
                actual["constructed_temporal_recall"]["denominator"],
            ),
            (1, 1),
        ),
        ("invalid_temporal_success", actual["invalid_temporal_success"], 0),
        ("conversion_fixture_valid", actual["conversion_fixture_valid"], 1),
        (
            "conversion_fixture_temporal_success",
            actual["conversion_fixture_temporal_success"],
            1,
        ),
        (
            "conversion_fixture_conversions",
            actual["conversion_fixture_conversions"],
            1,
        ),
    ]
    return [
        {
            "check": name,
            "actual": value,
            "expected": expected,
            "pass": value == expected,
        }
        for name, value, expected in checks
    ]


def render_mixed_acceptance(results: list[dict[str, Any]]) -> str:
    lines = [
        "# MVE-2 mixed-input denominator acceptance",
        "",
        "The mixed fixture is a contract test, not a physical result. It contains "
        "real-like records, one constructed record, one fixture with a traceable "
        "cross-domain conversion, invalid real-like records and a duplicate "
        "`episode_id`.",
        "",
        "| Check | Actual | Expected | Result |",
        "|---|---|---|---|",
    ]
    for row in results:
        lines.append(
            f"| {row['check']} | {row['actual']} | {row['expected']} | "
            f"{'PASS' if row['pass'] else 'FAIL'} |"
        )
    return "\n".join(lines) + "\n"


def render_denominators(denominators: dict[str, Any]) -> str:
    summary = denominators["summary"]
    lines = [
        "# MVE-2 input partition",
        "",
        "| Bucket | Count |",
        "|---|---:|",
        f"| Inputs | {summary['inputs']} |",
        f"| Valid records | {summary['valid']} |",
        f"| Invalid records | {summary['invalid']} |",
        f"| Duplicate `episode_id` records | {summary['duplicates']} |",
        f"| Assessable (GT present) | {summary['assessable']} |",
        f"| Not assessable | {summary['not_assessable']} |",
        f"| Formal eligible (real + independent + valid) | {summary['formal_eligible']} |",
        f"| Constructed | {summary['constructed']} |",
        f"| Fixture | {summary['fixture']} |",
        f"| Conflict groups | {denominators['conflicts']} |",
        f"| Formal positives | {denominators['formal']['positives']} |",
        f"| Formal negatives | {denominators['formal']['negatives']} |",
        f"| Constructed cases | {denominators['constructed']['records']} |",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "mve2_constructed.jsonl",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "data"
        / "mve2_precollection_run",
    )
    args = parser.parse_args()

    records = mve2_import.load_records(args.input)
    replay_records, rows, summary, conflicts = mve2_import.import_records(
        records
    )
    evaluate_rows(replay_records, rows)

    formal_records = [
        record
        for record in replay_records
        if record.get("mve2", {}).get("formal_eligible")
    ]
    constructed_records = [
        record
        for record in replay_records
        if record.get("mve2", {}).get("trial_class") == "constructed"
        and record.get("assessable")
    ]
    fixture_records = [
        record
        for record in replay_records
        if record.get("mve2", {}).get("trial_class") == "fixture"
        and record.get("assessable")
    ]

    formal_results = replay.evaluate(formal_records)
    constructed_results = replay.evaluate(constructed_records)
    denominators = {
        "summary": summary,
        "formal": {
            "records": len(formal_records),
            "positives": formal_results["counts"]["positive"],
            "negatives": formal_results["counts"]["negative"],
            "unknown_gt": formal_results["counts"]["unknown_ground_truth"],
            "independent": formal_results["counts"]["formal_independent"],
        },
        "constructed": {"records": len(constructed_records)},
        "fixture": {"records": len(fixture_records)},
        "duplicates": summary["duplicates"],
        "conflicts": len(conflicts),
    }
    mixed = any(
        str(row.get("episode_id") or "").startswith("mixed-") for row in rows
    )
    mixed_results = (
        mixed_acceptance_rows(
            rows,
            summary,
            conflicts,
            denominators,
            formal_results,
            constructed_results,
        )
        if mixed
        else []
    )
    acceptance = acceptance_rows(rows)

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    with (out / "episodes.jsonl").open("w", encoding="utf-8") as handle:
        for record in replay_records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    (out / "import_report.json").write_text(
        json.dumps(
            {"summary": summary, "rows": rows, "conflicts": conflicts},
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    (out / "import_report.md").write_text(
        render_import_markdown(rows, summary, conflicts), encoding="utf-8"
    )
    (out / "formal_replay_results.json").write_text(
        json.dumps({"episodes": formal_results}, indent=1) + "\n",
        encoding="utf-8",
    )
    (out / "formal_summary.md").write_text(
        render_group_summary(
            formal_results,
            "MVE-2 formal statistics — real trials with independent GT only",
            "Constructed, fixture, duplicate and invalid records are excluded.",
        ),
        encoding="utf-8",
    )
    (out / "constructed_replay_results.json").write_text(
        json.dumps({"episodes": constructed_results}, indent=1) + "\n",
        encoding="utf-8",
    )
    (out / "constructed_summary.md").write_text(
        render_group_summary(
            constructed_results,
            "MVE-2 constructed state logic — separate from the formal denominator",
            "Constructed fixture; not a physical success rate.",
        ),
        encoding="utf-8",
    )
    (out / "denominators.json").write_text(
        json.dumps(denominators, indent=1) + "\n", encoding="utf-8"
    )
    (out / "denominators.md").write_text(
        render_denominators(denominators), encoding="utf-8"
    )
    (out / "acceptance.json").write_text(
        json.dumps({"cases": acceptance}, indent=1) + "\n",
        encoding="utf-8",
    )
    (out / "acceptance.md").write_text(
        render_acceptance(acceptance), encoding="utf-8"
    )
    if mixed_results:
        (out / "mixed_acceptance.json").write_text(
            json.dumps({"checks": mixed_results}, indent=1) + "\n",
            encoding="utf-8",
        )
        (out / "mixed_acceptance.md").write_text(
            render_mixed_acceptance(mixed_results), encoding="utf-8"
        )

    print(render_import_markdown(rows, summary, conflicts))
    if acceptance:
        print(render_acceptance(acceptance))
    print(render_group_summary(
        formal_results,
        "MVE-2 formal statistics",
        "Real + independent + valid only; constructed/fixture/duplicate/invalid excluded.",
    ))
    print(render_group_summary(
        constructed_results,
        "MVE-2 constructed state logic",
        "Constructed only; not a physical success rate.",
    ))
    if mixed_results:
        print(render_mixed_acceptance(mixed_results))

    if summary["duplicates"]:
        print(
            "ERROR: duplicate episode_id detected; conflicting records "
            "retained for audit and excluded from the denominators."
        )
        return 3
    if acceptance and not all(row["pass"] for row in acceptance):
        return 2
    if mixed_results and not all(row["pass"] for row in mixed_results):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
