# Benchmark report — HexaShell MVE-1 cross-device categorical sorting (mock)

> Result: **inconclusive** — suite declares no thresholds; the result is informational.
> Suite: `hexashell-mve1-cross-device-v1` at level L2, data source `mock`.
> Operator: mve1-harness · Host: offline-workstation · Generated: 2026-12-07T12:07:30Z.
> Dataset: `benchmark-samples.jsonl` — 40 samples, 4 trials, sha256 `968f532da95d4facb3ceca037ff3e797ef3cafe1d620422752cd45c5a2ab4e83`.
> Suite spec: `benchmark-suite.yaml`, sha256 `065f2e7031754db9797384f1dc2fb48b3a34af183716b3902bc5d58d50ef9bd3`.
> Unit of analysis: `trial` — 4 independent groups; the suite-level rate is the mean of the per-group rates.

## Metrics

| Metric | Aggregate | Value | Unit |
|---|---|---:|---|
| `task_success_rate` | rate | 1 | ratio |

## Thresholds

| Metric | Aggregate | Rule | Actual | Result |
|---|---|---|---:|---|
| — | — | — | — | — |

## Limitations

- Mock gateway only; a success is a deterministic command/state model.
- No camera, perception, IK, contact, friction or physics.
- The four trial cells are device x layout; they are not independent hardware trials.
- No threshold is registered, so the benchmark result is informational.
- Data source is mock; this result is not a hardware or recorded-data result and must not be reported as one.
- A benchmark threshold is a project gate, not a safety certification.
- The unit of analysis is the declared trial: the suite-level rate is the mean of the per-trial rates, and the number of trials, not the number of rows, is the independent sample count.

## Notes

- MVE-1 deterministic mock baseline; four device x layout cells.

---

This is a benchmark report, not an acceptance report. It does not replace the source repository's `ACCEPTANCE.md`.
