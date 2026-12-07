# PiPER X tray — first real blind-test sampling pack

This pack is for the operator-side collection of the first real `blind_real`
tray trials. The experiment side stays offline; the actual placement session is
arranged separately by the owner.

## Current status

- **No `blind_real` trial exists in the archive yet.** The only side-observed
  completed placements (12-06 P03/P04) are already the fixed `regression`
  sample, so they cannot be reused as blind data.
- The 12-05 static side frames are calibration references, not trials.
- The pilot batch in `pilot/` reuses two real historical missing-observation
  trials only to test the import-rejection and real-invalid scoring paths. It is
  **not** formal data.

## Files

| File | Purpose |
|---|---|
| `sampling-plan.json` | formal quotas, strata targets, frozen units/tolerances, minimum evidence |
| `evidence-checklist.md` | per-trial evidence checklist and invalid-observation path |
| `observations-template.jsonl` | one `blind_real` observation template; replace placeholders |
| `labels-template.json` | separate label file template; label author must not see predictions |
| `pilot/batch.jsonl` + `pilot/labels.json` | real historical pilot for import/rejection/scoring tests |

## One rerun command

Replace `<workspace>` with the absolute workspace root. The command imports,
de-duplicates, writes rejected records, then scores with the frozen config.

```bash
cd <workspace>/.worktrees/hexashell-mve-20261207/experiments/20261207-piper-tray-acceptance

python3 blind_import.py \
  --batch data/sampling-pack/formal/batch.jsonl \
  --labels data/sampling-pack/formal/labels.json \
  --config data/blind-config.json \
  --workspace-root <workspace> \
  --validator-path run_validator.py \
  --out data/formal-out

python3 run_validator.py \
  --workspace-root <workspace> \
  --perception-root <workspace>/.worktrees/hexashell-mve-20261207-perception \
  --skills-root <workspace>/.worktrees/hexashell-mve-20261207-skills \
  --observations data/formal-out/blind-observations.jsonl \
  --known-trials data/formal-out/blind-known-trials.json \
  --out data/formal-out

python3 run_evaluator.py \
  --predictions data/formal-out/predictions.jsonl \
  --references data/formal-out/blind-references.json \
  --rejected data/formal-out/blind-rejected.jsonl \
  --plan data/sampling-pack/sampling-plan.json \
  --out data/formal-out
```

`data/formal-out/summary.json` reports:

- `blind_real.performance`: false-positive rate and seated recall from
  scoreable blind_real trials only; a zero denominator is `not_estimable`;
- `blind_real.readiness`: unique-blind-real quotas and gaps, separate from the
  performance verdict;
- `blind_real.coverage`: stratum counts and gaps;
- `real_invalid_observations`: trial ID, reason and evidence for every real
  invalid or import-rejected trial.

## Pilot test

```bash
python3 blind_import.py \
  --batch data/sampling-pack/pilot/batch.jsonl \
  --labels data/sampling-pack/pilot/labels.json \
  --config data/blind-config.json \
  --workspace-root <workspace> \
  --validator-path run_validator.py \
  --out data/pilot-out
```

The pilot expects one rejected real trial (`raw_hash_count_mismatch`) and one
imported real missing-observation trial. Then run the validator and evaluator
with `--rejected data/pilot-out/blind-rejected.jsonl`; both count under
`blind_real_pilot`, never in the formal 20/20/10.

## Rules

- One row per unique `trial_id`; never reuse an ID.
- A rejected trial remains visible in `blind-rejected.jsonl` and in the score.
- A trial appearing in both `regression` and `blind_real` is quarantined, not
  merged.
- The label author must not see validator predictions or overlays.
- Pilot samples may tune thresholds or calibration; the formal holdout is
  collected after those are frozen.
