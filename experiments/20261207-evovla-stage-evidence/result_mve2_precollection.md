# MVE-2 pre-collection hardening — offline result

> Status: **offline hardening complete; three constructed acceptance cases
> 3/3 PASS; mixed denominator fixture 19/19 PASS; no physical data.**
> Date: 2026-12-08. Branch base: latest `origin/main` `bf48214` plus the
> cherry-picked MVE-2 increment `5f3108d`. The MVE-1 frozen data and v1/v2
> results are byte-identical to `b4fcb43`. No robot, camera, DDS, serial or
> motion.

## 1. What changed

The previous MVE-2 entry connected the collection record to the replay but
accepted records that a real pre-collection would reject. This round adds:

| Guard | Behaviour |
|---|---|
| Capture time source | release/side/top must be `sensor_capture`/`captured`; `derived`/`file_mtime`/`session_log`/missing is an explicit reason and the temporal group cannot succeed |
| Clock-domain conversion | a cross-domain view needs a `time_conversion` with `from_domain`, `to_domain`, finite `offset_ms`, `method` and `evidence`; `t_target = t_source + offset_ms`; the conversion is recorded in the audit row |
| Side-depth calibration | `views.side_depth.calibration_id` is required (`side_depth_calibration_missing`) |
| Per-frame depth sequence | values from side frames or `bottom_values_mm`; the count must match the frames, no missing/non-finite values (`depth_sequence_missing`, `depth_sequence_frame_mismatch`, `depth_sequence_non_finite`, `depth_sequence_invalid`) |
| Duplicate `episode_id` | detected before aggregation; every conflicting record retained under `conflicts`, marked `duplicate_episode_id`, excluded from every denominator, entry exits 3 |
| Denominators | formal = real + independent + valid, not duplicate; constructed and fixture reported separately; invalid/duplicate excluded |

The temporal group now checks `mve2.validation.status` before the spatial
verdict. Any of the guards above therefore makes T `unknown`, never `success`.
MVE-1 records have no `mve2` field, so their v1/v2 outputs are unchanged.

## 2. Counterexample regressions

All cases run through `tools/mve2_import.py --self-test` and the mixed fixture.

| Case | Reason | T verdict |
|---|---|---|
| Missing side calibration | `side_depth_calibration_missing` | unknown |
| Missing per-frame depth sequence | `depth_sequence_missing` | unknown |
| Sequence/frame mismatch (3 values, 4 frames) | `depth_sequence_frame_mismatch` | unknown |
| Non-finite depth value (`"NaN"`) | `depth_sequence_non_finite` | unknown |
| Cross-domain, no conversion | `clock_domain_mismatch` | unknown |
| Cross-domain, traceable conversion | valid, 1 conversion applied | success |
| Release time source = file mtime | `release_time_source_not_captured` | unknown |
| Side time source = file mtime | `side_time_source_not_captured` | unknown |
| Duplicate `episode_id` | `duplicate_episode_id`, 2 records retained, exit 3 | unknown (not assessable) |

The conversion fixture is `mixed-cross-domain-with-conversion`: side frames at
`11:59:59.100`–`.400`, offset `+1000 ms`, release `12:00:00.000`; after
conversion the frame span is 300 ms and release-to-first/last are 100/400 ms.

## 3. Original three constructed cases

| Case | Status | Frame span | Release→first | Release→last | B | B+spatial | B+spatial+temporal | Result |
|---|---|---|---:|---:|---:|---|---|---|---|
| `mve2-constructed-stable-seated` | valid | 300 ms | 100 ms | 400 ms | success | success | success | PASS |
| `mve2-constructed-missing-release` | invalid / `release_time_missing` | 300 ms | null | null | success | success | unknown (`release_time_missing`) | PASS |
| `mve2-constructed-rebound` | valid | 300 ms | 100 ms | 400 ms | success | success | failure (`rebound_in_window`) | PASS |

All three still pass through the hardened entry. The constructed metrics are
reported separately from the formal denominator.

## 4. Mixed denominator fixture

`data/mve2_mixed_fixture.jsonl` is a contract test, not a physical result.
Eleven inputs:

| Bucket | Count |
|---|---:|
| Inputs | 11 |
| Valid | 4 |
| Invalid | 5 |
| Duplicate `episode_id` records | 2 |
| Assessable (GT present) | 9 |
| Not assessable | 2 |
| Formal eligible (real + independent + valid) | 2 |
| Constructed | 1 |
| Fixture | 1 |
| Conflict groups | 1 |
| Formal positives / negatives | 1 / 1 |

Formal metrics on the two eligible trials:

| Group | False advance | Recall | Coverage | Unknown |
|---|---:|---:|---:|---:|
| A | 1/1 | 1/1 | 2/2 | 0/2 |
| B | 1/1 | 1/1 | 2/2 | 0/2 |
| B+spatial | 1/1 | 1/1 | 2/2 | 0/2 |
| B+spatial+temporal | **0/1** | 1/1 | 2/2 | 0/2 |

The constructed record is one stable positive; the constructed T recall is 1/1.
The invalid records (missing calibration, missing depth, mismatch, non-finite,
cross-domain without conversion) all have T `unknown`; `invalid_temporal_success
= 0`. The traceable conversion fixture is valid and T `success`, with one
conversion applied. The mixed acceptance is **19/19 PASS**.

Duplicate `episode_id` error: the entry writes the audit outputs, prints
`ERROR: duplicate episode_id detected`, and exits **3**. Both conflicting
records are retained; neither enters a denominator.

## 5. MVE-1 baseline preservation

A temporary copy ran `bash reproduce_followup.sh`; all nine MVE-1 artifacts
match `b4fcb43` byte-for-byte:

| Artifact | SHA-256 | Match |
|---|---|---|
| `data/episodes.jsonl` | `0dd554b7…` | yes |
| `data/constructed.jsonl` | `29550d19…` | yes |
| `data/sources.json` | `274f671b…` | yes |
| `data/replay_results.json` | `b98d9cf6…` | yes |
| `data/replay_summary.md` | `e5562787…` | yes |
| `data/replay_results_v2.json` | `9e851962…` | yes |
| `data/replay_summary_v2.md` | `85587849…` | yes |
| `data/anomaly_before_after.json` | `328dd7f8…` | yes |
| `data/anomaly_before_after.md` | `e2db7726…` | yes |

The MVE-2 validation precondition is inert for MVE-1 records (no `mve2` field),
which is why the v1/v2 outputs are unchanged.

## 6. Artifact hashes

| Artifact | SHA-256 |
|---|---|
| `data/mve2_constructed.jsonl` | `156af2c6…` |
| `data/mve2_mixed_fixture.jsonl` | `15b6a9f2…` |
| `data/mve2_precollection_constructed/acceptance.json` | `b8d15a19…` |
| `data/mve2_precollection_constructed/denominators.json` | `fc8aef77…` |
| `data/mve2_mixed_run/mixed_acceptance.json` | `1e01d04d…` |
| `data/mve2_mixed_run/denominators.json` | `d5cfbc85…` |

The full hash list is printed by `reproduce_mve2.sh`.

## 7. What the first real pre-collection still needs

The offline entry is working, but the following evidence does not exist yet:

1. **Measured gripper-width crossing event.** The release must be a captured
   event: the gripper-open command is accepted **and** the measured width
   crosses the release threshold. A command `COMPLETED` alone is not a release.
   The historical records log gripper feedback angles but do not pair them with
   a captured `t_release`; the first session must record that event.
2. **Camera capture clocks.** Side/depth and top frames must carry
   `sensor_capture` timestamps in a declared clock domain. The historical
   post-release observations are file/session derived; the 2026-12-06 records
   have no per-frame timestamps. The first session must record the sensor clock
   (or a traceable offset to the release clock) and exercise the
   `time_conversion` path if the views are on different clocks.
3. **Independent annotation source.** The current corpus has **0 independent
   human labels**. The 2026-12-06 GT is convergent (the side measurement is
   also B's input); the 2026-12-01 GT is the operator's after-run visual. The
   first pre-collection needs a view or reviewer the candidate does not consume,
   with `independence` and `reviewer` recorded.
4. **Side-depth calibration.** A pinned `calibration_id` and reference are
   required; the session must also provide the per-frame depth sequence (or a
   length-matched `bottom_values_mm`).
5. **Top and independent views.** The top view supplies the object–target
   association; the independent view must be separate and not consumed.
6. **Sample.** 30 independent positives and 30 independent negatives across
   seated/rim/lateral/wrong-slot/rebound, plus ≥10 invalid; the constructed and
   mixed fixtures do not count toward those denominators.
7. **Authorization.** A separate, explicit, per-session operator authorization;
   no motion from the importer, replay or CI.

## 8. Commands run

```bash
cd experiments/20261207-evovla-stage-evidence
python3 tools/mve2_import.py --self-test
python3 tools/mve2_run.py \
  --input data/mve2_constructed.jsonl \
  --out-dir data/mve2_precollection_constructed
python3 tools/mve2_run.py \
  --input data/mve2_mixed_fixture.jsonl \
  --out-dir data/mve2_mixed_run          # exit 3 expected
bash reproduce_mve2.sh
# temporary copy:
bash reproduce_followup.sh
bash scripts/check_repo_gate.sh
```

## 9. Verdict

The import and replay path is working offline on the hardened contract: the
three constructed cases pass, the mixed denominator fixture passes 19/19, the
duplicate-ID conflict is retained and errors with exit 3, and the nine MVE-1
artifacts remain byte-identical to `b4fcb43`. The first real pre-collection has
**not** run. It remains gated on the captured gripper-width crossing event, the
camera capture clocks, the independent annotation source, the side-depth
calibration/depth sequence, the 30/30 sample and a separate operator
authorization. No physical success rate, recall or promotion decision is
claimed.
