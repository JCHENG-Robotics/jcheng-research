# MVE-2 offline import and constructed acceptance — result

> Status: **import/replay entry working; 3/3 constructed acceptance cases pass;
> no physical data.** Date: 2026-12-07. Base: `b4fcb43` (MVE-1 snapshot).
> The MVE-1 frozen manifests, v1/v2 results and commit history are unchanged.
> Offline only: no robot, camera, DDS, serial or motion.

## 1. What was missing

`collection_design.md` §6 showed a conceptual record. Fed directly to
`replay.py`, its 1 input became 0 assessable records: the collection record has
`views`/`candidate_features`/`ground_truth`, while the replay expects
`b_measurement`/`after_release`/`ground_truth` with a release-triggered timing
block. The data contract was not connected.

The fix is [collection_import.md](collection_import.md), implemented in:

| Entry | Role |
|---|---|
| `tools/mve2_import.py` | converts one collection record to the replay record; validates IDs, timing and candidate features; preserves the physical label, independence and invalid reason |
| `tools/mve2_run.py` | runs the importer, then A/B/B+spatial/B+spatial+temporal; writes per-record verdicts, metrics and the three acceptance cases |
| `data/mve2_constructed.jsonl` | three constructed records used as the end-to-end acceptance input |
| `reproduce_mve2.sh` | one-command reproduction |

Result: **3 inputs → 3 assessable records, 0 dropped.** The invalid release
record is preserved with `release_time_missing`, not silently removed.

## 2. Three per-record outputs

| Case | Status | Validation reason | Frame span | Release→first | Release→last | B | B+spatial | B+spatial+temporal | Changed by | Candidate-only |
|---|---|---|---:|---:|---:|---|---|---|---|---|
| `mve2-constructed-stable-seated` | valid | — | 300 ms | 100 ms | 400 ms | success | success | **success** | none | pass |
| `mve2-constructed-missing-release` | invalid | `release_time_missing` | 300 ms | null | null | success | success | **unknown** (`release_time_missing`) | temporal | pass |
| `mve2-constructed-rebound` | valid | — | 300 ms | 100 ms | 400 ms | success | success | **failure** (`rebound_in_window`) | temporal | pass |

All three acceptance cases **PASS** against the pre-registered expectations:

1. stable seated → B, B+spatial and B+spatial+temporal are `success`;
2. missing release time → validation `invalid`/`release_time_missing`, B/S
   `success`, temporal `unknown` with that reason;
3. initial seated appearance then rebound → B/S `success`, temporal
   `failure`/`rebound_in_window`.

The `candidate_only_check` re-runs the classifiers on a copy without
`ground_truth` and confirms the labels are unchanged (3/3).

## 3. Constructed metrics (not a physical rate)

`replay.evaluate` over the three constructed records:

| Group | False advance | Recall | Coverage | Negative coverage | Unknown |
|---|---:|---:|---:|---:|---:|
| A command completion | 1/1 (100%) | 2/2 (100%) | 3/3 (100%) | 1/1 (100%) | 0/3 |
| B original single-point | 1/1 (100%) | 2/2 (100%) | 3/3 (100%) | 1/1 (100%) | 0/3 |
| B+spatial | 1/1 (100%) | 2/2 (100%) | 3/3 (100%) | 1/1 (100%) | 0/3 |
| B+spatial+temporal | **0/1 (0%)** | 1/2 (50%) | 2/3 (66.7%) | 1/1 (100%) | 1/3 |

The formal subset is empty (`independence=constructed`); the result is a
constructed state-logic check, not a physical success rate. The temporal group
removes the rebound false advance and abstains on the missing-release positive;
the constructed recall loss is the expected cost of the timing precondition.

## 4. Timing: window span vs time since release

The importer stores both quantities separately:

| Quantity | Stable / rebound | Missing release |
|---|---:|---:|
| `frame_span_ms` (last frame − first frame) | 300 ms | 300 ms |
| `release_to_first_ms` | 100 ms | null |
| `release_to_last_ms` | 400 ms | null |
| `within_2s` | true | null |
| `mve2.timing.valid` | true | false |
| `mve2.timing.reason` | null | `release_time_missing` |

The 300 ms is the evidence window's own span. The release-to-first/last values
are separate. No 2 s hardware window is claimed: the constructed frames are
synthetic. The first real pre-collection must record the same two quantities
from captured timestamps.

## 5. Baseline preservation (temporary copy)

A temporary copy of the experiment was run with `bash reproduce_followup.sh`.
The MVE-1 frozen data and the original v1/v2 results match `b4fcb43`
byte-for-byte:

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

The temporary `reproduce_followup.sh` exited 0. The MVE-2 timing precondition
in `replay.py` is inert for MVE-1 records (no `mve2` field), which is why the
v1/v2 outputs are unchanged.

## 6. MVE-2 artifact hashes

| Artifact | SHA-256 |
|---|---|
| `data/mve2_constructed.jsonl` | `af3bbf816aa590c69fda3ae231f879cc8d8ceda0c949a749baf3e9937bd0ca59` |
| `data/mve2_run/episodes.jsonl` | `57b61fda6f2d69849d4a60bca00d361dba41e81a6df6aeca0fdb1e579b3539be` |
| `data/mve2_run/import_report.json` | `b19b98cc7f69a8b9b7f7131d138e9dc53f8d3f1dfe6ace4892c758bf53b10c3e` |
| `data/mve2_run/import_report.md` | `94e138f3ab6bc33b65a9614732c1a17ea5527ec06b2c927686f905c51274e8fb` |
| `data/mve2_run/replay_results.json` | `532a03d887912ffca55fea6801f1f72d449f25a41392f133ba62e5f2f02ca772` |
| `data/mve2_run/replay_summary.md` | `97d43a1bc17a6f863b84343281e5257cd7b2124a3120dda8b362b1156e0d68ca` |
| `data/mve2_run/acceptance.json` | `b8d15a190ef9be63ea3d138ace9203e9b40ac2bc408e23c844bb50bfb2ead3c1` |
| `data/mve2_run/acceptance.md` | `d90447bb0558365ad0dd99b11bb388bb3e9c0c76d880d71c1a4ce6771f5757da` |

## 7. Commands run

```bash
cd experiments/20261207-evovla-stage-evidence
python3 tools/mve2_import.py --self-test
python3 tools/mve2_import.py \
  --input data/mve2_constructed.jsonl \
  --out-episodes data/mve2_run/episodes.jsonl \
  --out-report data/mve2_run/import_report.json \
  --out-markdown data/mve2_run/import_report.md
python3 tools/mve2_run.py \
  --input data/mve2_constructed.jsonl \
  --out-dir data/mve2_run
bash reproduce_mve2.sh
# temporary copy:
bash reproduce_followup.sh
```

## 8. First real pre-collection: acceptance checklist and conditions

The handoff checklist is [collection_import.md](collection_import.md) §7. The
~10 items:

1. release event captured from the gripper-open/width crossing, tz-aware, with a
   declared clock domain;
2. every candidate frame in the same clock domain, first ≥ release and last
   ≤ release + 2.0 s; frame span and release-to-first/last stored separately;
3. side/depth and top views calibrated and pinned; the independent GT view is
   not consumed by the candidate;
4. GT label from the independent view or a blind human review, with independence
   and reviewer recorded;
5. unique episode/session/attempt IDs; related frames grouped by episode;
6. candidate features complete: bottom, dy, width, expected depth, tolerance,
   sigma, values, visibility, association, timestamp class;
7. calibration IDs and clock offsets recorded;
8. every input appears with a verdict or a specific invalid reason; invalid
   records are not dropped;
9. the three constructed cases and `reproduce_mve2.sh` pass offline;
10. a separate, explicit, per-session operator authorization; no motion from
    the importer, replay or CI; the hardware workflow and stop rules apply.

Conditions that still affect the first pre-collection:

- **Authorization:** the session is not authorized by this repository. The
  operator must authorize each session separately.
- **Release trigger:** the release event must be observable and timestamped; a
  command `COMPLETED` alone is not a release trigger.
- **Clock domain:** the release and frames must share a declared clock or an
  explicit offset. The current importer rejects naive/mismatched timestamps for
  the temporal verdict.
- **Independent truth:** the current corpus has no independent human label. The
  first collection must provide one; otherwise the result stays exploratory.
- **View mapping:** the importer assumes side/depth carries the height/lateral
  candidate features and top carries the object–target association. A different
  view assignment must be mapped explicitly, not assumed.
- **Reference values:** the default `expected_depth_m=0.00446` and
  `tolerance_m=0.002` are the MVE-1 reference/values; the real session must
  measure and pin its own seated reference and tolerance.
- **Sample:** 30 independent positives and 30 independent negatives across
  seated/rim/lateral/wrong-slot/rebound, plus ≥10 invalid; the constructed
  three cases do not count toward those denominators.

## 9. Verdict

The **import and replay path is working offline**: three inputs become three
traceable records, the invalid release record is preserved with an explicit
reason, and the three constructed acceptance cases pass. The first real
pre-collection has **not** been run; it remains gated on the authorization,
captured timestamps, independent truth and the checklist above. No physical
success rate, recall or promotion decision is claimed.
