# SGC offline E2E — scenario → applications → skills → replay → evidence

> Status: **experiment complete, L4 replay only**, 2026-12-06. No robot,
> camera, DDS or motion. The scenario remains `Unverified`; none of its
> vial/rack success conditions is assessed.

## Question

Can a declared scenario, the applications consumer adapter candidate and the
skills replay provider produce a hash-pinned evidence dataset that the
benchmark harness can evaluate, without a hardware path or a second source of
truth?

## Inputs

| Input | Identity |
|---|---|
| Scenario | `jcheng-scenarios` `reagent_transfer` 0.1.0 (tray/frame proxy) |
| Applications | PR #35 adapter candidate, commit `c739f92` |
| Skills | PR #5 replay corpus, commit `e9a86e3`, manifest `gen1.replay.20261206` |
| Benchmark | suite `sgc-offline-e2e-v1`, PR #16 |
| Records | four hash-pinned records: align failed, grasp 58.1 succeeded, insertion seated, place tray-failed |

## Method

`runner.py`:

1. Reads the scenario, task, evaluation and capability-requirements YAML and
   hashes them.
2. Runs `jcheng_skills test-provider --provider replay.recorded --record ...`
   for each case; the skills CLI builds the invocation from the record.
3. Maps the `skill-result.v1` result to the candidate
   `jcheng.skill-consumer.v1` shape. The mapping is explicit:
   - the replay status stays `replayed` / `historical` / `not_attempted`;
   - top-level `physical` becomes `not_assessed` (the recorded physical moves
     into the replay block), because the candidate contract forbids a replay
     from claiming a verified physical state;
   - the record SHA-256 comes from the replay manifest, not from the skills
     result (the result exposes the dataset hash, not the per-record hash).
4. Resolves and validates the mapped result with the applications
   `CatalogSkillConsumer`: identity, observation, required postconditions,
   evidence class, status and replay hash.
5. Writes `evidence/samples.jsonl`, `evidence/scenario.json` and
   `evidence/summary.json`.

## Result

| Case | Recorded | Expected | Match | Consumer |
|---|---|---|---|---|
| `precision.align` five-point | failed | failed | yes | accepted |
| `verify_grasp` 58.1 mm | succeeded | succeeded | yes | accepted |
| `verify_insertion` seated | succeeded | succeeded | yes | accepted |
| `place` tray-failed | failed | failed | yes | accepted |

4/4 classification matches, 4/4 consumer accepted, one trial group. The
benchmark report is `pass` against the pre-registered `rate >= 1.0` plumbing
gate.

## What this supports

- The scenario declaration can feed an offline replay chain with no device or
  network path.
- The consumer candidate resolves exact skill versions and rejects a result
  that omits a required postcondition or claims a replay physical state.
- A real failure stays failed through the chain.
- The evidence dataset is reproducible from the record hashes and the scenario
  file hashes.

## What this does not support

- Any reagent-transfer success rate, uprightness, spill or cycle-time metric;
  all seven scenario metrics are listed as not computed.
- A physical capability, a hardware result or a safety claim.
- Contract acceptance: the adapter is a candidate and the mapping is explicit,
  not an accepted contract.
- Statistical independence: four different records are a plumbing check, not
  four trials of one task.

## Gaps found

1. The skills replay result exposes `dataset_sha256` but not the per-record
   SHA-256; the experiment reads it from the manifest. The consumer contract
   requires `record_sha256`, so the producer should expose it when it adopts the
   contract.
2. The skills replay result sets top-level `physical` to the recorded value
   (e.g. `verified`); the candidate contract requires a replay to be
   `not_assessed`. The experiment maps it explicitly. This is a contract-level
   difference for the producer, not silently accepted.
3. The scenario's vial/rack conditions cannot be evaluated from a tray/frame
   replay. The E2E is a plumbing demonstration only.

## Reproduce

```bash
python3 experiments/20261206-sgc-offline-e2e/runner.py \
  --root /path/to/jcheng-robotics \
  --out experiments/20261206-sgc-offline-e2e/evidence

cd jcheng-benchmark
PYTHONPATH=src python3 -m jcheng_benchmark run \
  --spec benchmarks/suites/sgc-offline-e2e-v1.yaml \
  --data ../../benchmark-data/20261206_sgc_e2e/samples.jsonl \
  --json evidence/benchmark_20261206_sgc_e2e/report.json \
  --markdown evidence/benchmark_20261206_sgc_e2e/report.md
```

The runner reads the applications and skills worktrees; both are pinned in the
experiment README, not imported by a product runtime.

## Related

- `jcheng-scenarios/scenarios/reagent_transfer/`
- `jcheng-skills` PR #5, `docs/REPLAY_PROVIDER.md`
- `jcheng-applications` PR #35, `docs/SKILL_CONSUMER_ADAPTER.md`
- `jcheng-benchmark` PR #16, `benchmarks/suites/sgc-offline-e2e-v1.yaml`
- `jcheng-interfaces` PR #40, skill consumer contract review
