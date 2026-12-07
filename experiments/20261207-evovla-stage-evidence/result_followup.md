# MVE-1 follow-up result — spatial control vs temporal increment

> Status: **exploratory follow-up replay complete; formal holdout
> INCONCLUSIVE.** Date: 2026-12-07. No robot, camera, DDS, serial or motion.
> Base commit: `1cfd999fc13de8ab7915c65c1950098f7155271a`.
> The original [design.md](design.md), [result.md](result.md),
> `data/episodes.jsonl`, `data/constructed.jsonl`, `data/sources.json`,
> `data/replay_results.json` and `data/replay_summary.md` are unchanged.
> This file is the follow-up; the v1 snapshot is
> `tools/replay_v1_snapshot.py`.

## 1. What changed

1. **Invalid-input validation.** The depth-mode success path now requires
   `dy_mm` to exist and be finite, and the window span to be finite and
   non-negative. A missing/non-finite lateral offset or an invalid window
   returns `unknown` when there is no other valid failure evidence.
2. **Three-group split.** The original B and C are now:
   - **B** — the original single-point geometric verdict;
   - **B+spatial** — B plus lateral offset and the post-release object–target
     association;
   - **B+spatial+temporal** — the spatial group plus window stability, timestamp
     validity and invalidation.
   The last two share the same spatial rule, thresholds and observation source.
3. **Preserved snapshots.** The original v1 harness is copied to
   `tools/replay_v1_snapshot.py`; `reproduce.sh` uses it, so the original result
   hashes are reproduced exactly. The updated `replay.py` writes the `_v2`
   artifacts.

## 2. Invalid-input verdicts before and after

The cases use one valid seated measurement; only the named input differs.

| Case | Input | v1 (before) | v2 (after) | v2 reason |
|---|---|---|---|---|
| `valid_seated` | valid seated control | success | success | `spatial_success_window_ok` |
| `valid_lateral` | valid lateral over-threshold control (`dy = −7 mm`) | failure | failure | `spatial:lateral_offset` |
| `missing_dy` | depth mode without `dy_mm` | **success** | **unknown** | `spatial:lateral_missing` |
| `nan_dy` | `dy_mm = NaN` | **success** | **unknown** | `spatial:lateral_non_finite` |
| `negative_window` | `window_span_ms = −1` | **success** | **unknown** | `window_span_negative` |
| `negative_window_with_lateral` | negative window plus a valid lateral failure | failure | failure | `spatial:lateral_offset` |

The three invalid inputs no longer reach `success`. The normal seated path and
the valid lateral over-threshold path are unchanged. The combined negative
window + lateral case stays a failure, so an invalid window does not hide a
valid failure observation. Source: `data/anomaly_before_after.json` /
`.md`.

## 3. Three-group metrics (same six historical episodes)

| Group | False advance | True-success recall | Decision coverage | Negative coverage | Unknown rate | p50 / p95 latency |
|---|---:|---:|---:|---:|---:|---:|
| **A** command completion | **5/5 (100%)** | 0/0 — NOT_ESTIMABLE | 6/6 (100%) | 5/5 (100%) | 0/6 (0%) | 0 ms / 0 ms (n=6) |
| **B** original single-point geometric | **2/5 (40%)** | 0/0 — NOT_ESTIMABLE | 2/6 (33.3%) | 2/5 (40%) | 4/6 (66.7%) | 6595 / 6996 ms (n=2) |
| **B+spatial** | **0/5 (0%)** | 0/0 — NOT_ESTIMABLE | 4/6 (66.7%) | 4/5 (80%) | 2/6 (33.3%) | 6595 / 6996 ms (n=2, 2 missing) |
| **B+spatial+temporal** | **0/5 (0%)** | 0/0 — NOT_ESTIMABLE | 4/6 (66.7%) | 4/5 (80%) | 2/6 (33.3%) | 6595 / 6996 ms (n=2, 2 missing) |

Denominators: 5 GT-negative, 0 GT-positive, 6 assessable. Recall is `0/0` and
NOT_ESTIMABLE. The formal conclusion remains `inconclusive`; the one-sided 95%
binomial upper bound for 0/5 is ~45.1%, so 0/5 is not a rate claim.

The latency values are the **post-retreat measurement latency** from the
2026-12-06 logs, not the short-window duration. The two 2026-12-01
after-release crops have no measurable release-to-capture latency. The window
span itself is 133 ms nominal for the four-frame series; see §6.

## 4. Per-episode verdicts and change attribution

| Episode | GT | A | B | B+spatial | B+spatial+temporal | Changed by |
|---|---|---|---|---|---|---|
| 20261201-P01 | unknown | success | unknown (`no_post_release_measurement`) | unknown (`no_valid_spatial_verdict`) | unknown (`spatial:no_valid_spatial_verdict`) | none |
| 20261201-P03 | failure | success | unknown (`no_post_release_measurement`) | **failure** (`post_release_outside_target`) | failure (`spatial:post_release_outside_target`) | **spatial** |
| 20261201-P04 | failure | success | unknown (`no_post_release_measurement`) | **failure** (`post_release_outside_target`) | failure (`spatial:post_release_outside_target`) | **spatial** |
| 20261204-P01 | failure | success | unknown (`no_post_release_measurement`) | unknown (`no_valid_spatial_verdict`) | unknown (`spatial:no_valid_spatial_verdict`) | none |
| 20261206-P03 | failure | success | success (`depth_within_tolerance`) | **failure** (`lateral_offset`) | failure (`spatial:lateral_offset`) | **spatial** |
| 20261206-P04 | failure | success | success (`depth_within_tolerance`) | **failure** (`lateral_offset`) | failure (`spatial:lateral_offset`) | **spatial** |

**Historical counts:** spatial evidence changed **4 of 6** episodes; temporal
evidence changed **0 of 6**. The independent review is confirmed on the same
manifest: B+spatial alone reproduces every original C verdict.

**Why the temporal group changed 0 historical verdicts:** on this corpus the
operative defect is the lateral blindness of B, not an unstable or stale
window. The two 2026-12-06 measurements already have four frames with a
0.22/0.24 mm sigma and a 0.04/0.16 mm range; the window checks pass. The
2026-12-01 failures are caught by the post-release association, which is
spatial. The temporal checks are a validity gate, not an additional historical
detector.

## 5. Constructed / simulated state logic (separate)

All 12 cases match their pre-registered B, spatial and temporal expectations.

| Case | Class | B | B+spatial | B+spatial+temporal | Changed by |
|---|---|---|---|---|---|
| `constructed-side-seated-single` | constructed | success | success | unknown (`window_needs_two_frames`) | **temporal** |
| `constructed-side-seated-window` | constructed | success | success | success | none |
| `constructed-side-rim44` | constructed | failure | failure | failure | none |
| `constructed-side-rim24` | constructed | failure | failure | failure | none |
| `constructed-side-empty` | constructed | failure | failure | failure | none |
| `sim-slot-center` | simulated | success | success | success | none |
| `sim-slot-offset2mm` | simulated | unknown | failure (`rim_blocked_over_insertion`) | failure | **spatial** |
| `sim-demo-chain` | simulated | success | failure (`lateral_offset`) | failure | **spatial** |
| `synthetic-seated-stable` | synthetic | success | success | success | none |
| `synthetic-rebound` | synthetic | success | success | **failure** (`rebound_in_window`) | **temporal** |
| `synthetic-stale` | synthetic | success | success | unknown (`window_span_too_long`) | **temporal** |
| `synthetic-occluded` | synthetic | success | success | unknown (`target_not_visible`) | **temporal** |

**Constructed counts:** spatial evidence changed **2** cases; temporal evidence
changed **4** cases. The named temporal categories are:

- **rebound:** `synthetic-rebound` → failure (`rebound_in_window`);
- **stale:** `synthetic-stale` → unknown (`window_span_too_long`, 5000 ms);
- **occlusion:** `synthetic-occluded` → unknown (`target_not_visible`; the mask
  is also fragmented).

The fourth temporal change is the single-frame window case
(`constructed-side-seated-single` → unknown); it validates the two-frame rule,
not one of the three named categories. These are state-logic cases, not
physical results.

## 6. Window duration vs time since release

These are different quantities and are reported separately:

| Quantity | Historical value | Source |
|---|---|---|
| Evidence-window span (`window_span_ms`) | 133 ms nominal for the 2026-12-06 four-frame series; 100 ms in the constructed short-window cases | four frames at a nominal 30 Hz; the 2026-12-06 record has no per-frame timestamp |
| Release-to-measurement latency | 6.15 s and 7.04 s retreats; p50 6595 ms, p95 6996 ms (n=2) | `place_run3/4.log` retreat durations + the window |
| Release-to-capture, 2026-12-01 | not recorded; the after-run crops have no release-to-capture time | `latency_ms` null |
| Release-to-capture, 2026-12-05 | the two seated captures are 26 min apart; not a release window | file mtimes 22:27 / 22:53 |
| Timestamp class | 2026-12-06 `derived` (file/session); 2026-12-01 `derived` (session finish); 2026-12-04 `derived` (run report finish); no `captured` hardware timestamp for the historical post observations | `data/episodes.jsonl` |

The 6.6 s p50 is **not** a short-window result. The 133 ms is the window's own
duration, but it starts after the retreat. The real short-window benefit is
untested until a release-triggered, captured-timestamp collection exists; see
[collection_design.md](collection_design.md).

## 7. Formal status and boundary

**INCONCLUSIVE** for the real episodes: 0 positives, 5 negatives, 1 unknown,
0 independent labels. Recall is NOT_ESTIMABLE. The follow-up is an exploratory
mechanism check on one cell, one tray, one operator and one target. It does not
validate `verification.verify_insertion`, does not authorize motion and does
not support a supermarket, ore-sorting or visual-scoring promotion decision.

## 8. Commands run

```bash
cd experiments/20261207-evovla-stage-evidence
python3 replay.py --self-test
bash reproduce.sh                    # v1 snapshot; original hashes
python3 replay.py \
  --episodes data/episodes.jsonl \
  --constructed data/constructed.jsonl \
  --json data/replay_results_v2.json \
  --markdown data/replay_summary_v2.md
python3 tools/anomaly_before_after.py \
  --out-json data/anomaly_before_after.json \
  --out-markdown data/anomaly_before_after.md
bash scripts/check_repo_gate.sh      # from the repository root
```

Or run the combined path: `bash reproduce_followup.sh`.

## 9. Artifact hashes

| Artifact | SHA-256 |
|---|---|
| `data/replay_results.json` (original v1) | `b98d9cf6a0a9636f5874f9a1c61cf896fa06019f503be4da46c3cdad029cb6f7` |
| `data/replay_summary.md` (original v1) | `e55627875a670f9dc0087af2d635e25135f4d2feae0799fe0302bc6548cc520f` |
| `data/replay_results_v2.json` | `9e851962907f3e55507294c9f9bf9e975209c2b22f506f6ca96697049cb99d84` |
| `data/replay_summary_v2.md` | `8558784972d491078c5f65f7cf2f62df3ee81aab974ff531fb436f5cb42c0ac1` |
| `data/anomaly_before_after.json` | `328dd7f86f9f9485d382533cec0bfe299f6a7df98d16af8ac31beb242481f87e` |
| `data/anomaly_before_after.md` | `e2db7726b31b2c850263ea748270b40efd0b78fbec6c3bdbcb8c162be9816262` |

The original frozen manifests are unchanged:
`data/episodes.jsonl` `0dd554b7…`, `data/constructed.jsonl` `29550d19…`,
`data/sources.json` `274f671b…`.

## 10. Next collection

The handoff is [collection_design.md](collection_design.md): trigger from the
release event, record the first 2.0 s at 10–30 Hz with captured timestamps,
take ground truth from a view or independent reviewer the candidate does not
consume, and cover seated, rim, lateral offset, wrong slot and rebound. It is a
design only; the session needs separate authorization and remains out of scope
for this round.
