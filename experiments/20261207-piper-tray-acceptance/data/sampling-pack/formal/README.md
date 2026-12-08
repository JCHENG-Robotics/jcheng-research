# Formal blind_real batch

Fill `batch.jsonl` from `../observations-template.jsonl`: one row per unique
real trial, `split: blind_real`, `real_trial: true`, evidence paths, raw side
frames and hashes, calibration id/hash, timestamp/clock, observation status.

Fill `labels.json` from `../labels-template.json`: one independent label per
trial, written by a label custodian who has not seen any validator prediction
or overlay. Do not put labels in `batch.jsonl`.

Do not reuse a trial ID across regression, pilot and formal partitions. A
cross-partition trial is quarantined by the scorer.

Run the command in `../README.md` after both files are filled. An empty batch
is intentional here; it means no formal real trial has been collected yet.
