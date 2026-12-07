#!/usr/bin/env python3
"""MVE-2 offline end-to-end entry: collection record -> import -> B/S/T replay.

The entry reads the MVE-2 collection records, runs them through
`mve2_import.import_record`, and replays A/B/B+spatial/B+spatial+temporal with
the existing `replay.py` functions. It writes:

* `episodes.jsonl` — the converted replay records;
* `import_report.json` / `.md` — one audit row per input, with the invalid
  reason and the per-group verdicts;
* `replay_results.json` — the `replay.evaluate` payload;
* `replay_summary.md` — the group metrics;
* `acceptance.json` / `.md` — the three constructed end-to-end cases.

No device, DDS, camera or motion is used.

Usage:
    python3 tools/mve2_run.py \
        --input data/mve2_constructed.jsonl \
        --out-dir data/mve2_run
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


def render_import_markdown(rows: list[dict[str, Any]], summary: dict[str, Any]) -> str:
    lines = [
        "# MVE-2 import + replay",
        "",
        (
            f"Inputs: {summary['inputs']} · valid: {summary['valid']} · "
            f"invalid: {summary['invalid']} · assessable: "
            f"{summary['assessable']} · not assessable: "
            f"{summary['not_assessable']}"
        ),
        "",
        "| Episode | Source | Status | Reason | GT | B | B+spatial | B+spatial+temporal | Changed by | Candidate-only | Frame span ms | Release→first ms | Release→last ms |",
        "|---|---|---|---|---|---|---|---|---|---|---:|---:|---:|",
    ]
    for row in rows:
        timing = row["timing"]
        verdicts = row["verdicts"]
        lines.append(
            f"| {row['episode_id']} | {row['source']} | {row['status']} | "
            f"{row['reason'] or ''} | {row['ground_truth_label'] or ''} | "
            f"{verdicts['B']['label']} | {verdicts['spatial']['label']} | "
            f"{verdicts['temporal']['label']} ({verdicts['temporal']['reason']}) | "
            f"{row['changed_by']} | {row['candidate_only_check']} | "
            f"{timing['frame_span_ms']} | {timing['release_to_first_ms']} | "
            f"{timing['release_to_last_ms']} |"
        )
    return "\n".join(lines) + "\n"


def render_replay_summary(results: dict[str, Any]) -> str:
    counts = results["counts"]
    lines = [
        "# MVE-2 constructed replay summary",
        "",
        (
            "**Constructed fixture; not a physical success rate.** "
            f"Records: {counts['total_records']} · assessable: "
            f"{counts['assessable']} · positive: {counts['positive']} · "
            f"negative: {counts['negative']} · independent-GT: "
            f"{counts['formal_independent']}."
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
    lines.append("")
    lines.append(
        "The formal subset is empty because the records are constructed "
        "(`independence=constructed`); the formal conclusion is inconclusive."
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
        default=Path(__file__).resolve().parents[1] / "data" / "mve2_run",
    )
    args = parser.parse_args()

    records = mve2_import.load_records(args.input)
    replay_records, rows, summary = mve2_import.import_records(records)
    evaluate_rows(replay_records, rows)

    results = replay.evaluate(replay_records)
    acceptance = acceptance_rows(rows)

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    with (out / "episodes.jsonl").open("w", encoding="utf-8") as handle:
        for record in replay_records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    (out / "import_report.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=1) + "\n",
        encoding="utf-8",
    )
    (out / "import_report.md").write_text(
        render_import_markdown(rows, summary), encoding="utf-8"
    )
    (out / "replay_results.json").write_text(
        json.dumps({"episodes": results}, indent=1) + "\n", encoding="utf-8"
    )
    (out / "replay_summary.md").write_text(
        render_replay_summary(results), encoding="utf-8"
    )
    (out / "acceptance.json").write_text(
        json.dumps({"cases": acceptance}, indent=1) + "\n", encoding="utf-8"
    )
    (out / "acceptance.md").write_text(render_acceptance(acceptance), encoding="utf-8")

    print(render_import_markdown(rows, summary))
    print(render_acceptance(acceptance))
    if not all(row["pass"] for row in acceptance):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
