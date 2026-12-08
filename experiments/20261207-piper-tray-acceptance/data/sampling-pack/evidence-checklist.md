# Real-trial evidence checklist — PiPER X tray station

One row per unique `trial_id`. The label author must not see validator
predictions, overlays, the other label, or this experiment's `data/predictions.jsonl`.

## 1. Before the session

- [ ] Freeze `data/blind-config.json` (validator, skill, side camera, side-depth
      script, calibration hashes, units, coordinate direction, tolerances).
- [ ] Confirm the side camera and the placement logs share a comparable clock
      domain, or record both domains and the offset.
- [ ] Allocate trial IDs before motion; never reuse a trial ID.
- [ ] Name a label custodian who is not the operator and does not see the
      validator output.
- [ ] Decide pilot vs formal. A pilot may tune thresholds/calibration; it is
      marked `blind_real_pilot` and never counted in 20/20/10.

## 2. Every case

- [ ] **Actual placement proof**: gateway session or command log with the trial
      ID, arm/gripper commands, and release/retreat. `COMPLETED` alone is not a
      seating label.
- [ ] **Post-release raw side view**: four depth frames or one contour frame
      captured after release, from the frozen side camera pose. The empty-slot
      / seated reference must be from the same pose.
- [ ] **Timestamp**: capture time from camera metadata or the session log; keep
      `clock_domain` and whether it is comparable to the placement log. Do not
      invent a missing age; leave `age_ms` null.
- [ ] **Calibration**: calibration id and SHA-256 for the seated reference.
- [ ] **Trial link**: `trial_id`, `session_id`, `observation_status`
      (`valid` / `missing` / `stale` / `unjudgeable`), `link_basis`.
- [ ] **Raw hashes**: `raw_paths` and `raw_sha256` must have the same length;
      every file must exist and match. A mismatch is a rejected observation,
      not a reason to drop the trial.
- [ ] **Independent label**: second view or independent measurement, blind to
      predictions. Record `label`, `source`, `confidence`, `stratum`,
      `evidence_paths`, `calibration_id`, and whether it is independent.
- [ ] **No predictions** in the label file; no overlay derived from the
      validator.

## 3. Invalid observation

A real trial with a missing, stale or unjudgeable observation still needs:

- [ ] `trial_id` and the actual-placement proof;
- [ ] the reason (`missing_image`, `stale_observation`, `unlinkable_trial`,
      `calibration_mismatch`, `conflicting_observations`, etc.);
- [ ] `evidence_paths` to the session log and the failed/absent observation;
- [ ] an independent label if one exists. It is not required for the invalid
      quota, but it must not be invented.

Import rejection is not deletion: the importer writes the trial to
`blind-rejected.jsonl`, and the evaluator counts it as a real invalid
observation.

## 4. Minimum per stratum

| Stratum | Minimum | Required evidence |
|---|---:|---|
| `seated` | 20 | side view + independent seated label |
| `offset_left` | 4 | side view + independent not-seated label with left offset |
| `offset_right` | 4 | side view + independent not-seated label with right offset |
| `near_threshold` | 4 | side view + independent label; record the measured `dy` |
| `vertical_fail_lateral_aligned` | 4 | side view + independent label; vertical failure with lateral pass |
| `invalid` | 10 | proven trial + missing/stale/unjudgeable evidence + reason |

These are sampling targets, not performance acceptance criteria. The formal
performance verdict is separate from sample readiness.
