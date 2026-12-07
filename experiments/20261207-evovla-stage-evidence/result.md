# MVE-1 result — temporal stage evidence on the PiPER X tray replay

> Status: **exploratory retrospective replay complete; formal holdout
> INCONCLUSIVE.** Date: 2026-12-07. No robot, camera, DDS, serial or motion.
> Design: [design.md](design.md). Report:
> [EvoVLA stage evidence](../../reports/20261207-evovla-stage-evidence.md).
> Base: `jcheng-research` `7835e17` plus this branch.
> Evidence data stays in its original authorized location; only derived
> manifests, hashes and replay output are committed.

## 1. What was run

```bash
cd experiments/20261207-evovla-stage-evidence
python3 replay.py --self-test
python3 tools/build_manifest.py --root "$JCHENG_ROOT" --out data
python3 replay.py \
  --episodes data/episodes.jsonl \
  --constructed data/constructed.jsonl \
  --json data/replay_results.json \
  --markdown data/replay_summary.md
```

The replay is deterministic and standard-library only. It reads the frozen
JSONL manifests; it does not read an image, a bag or a device. The manifests
were rebuilt from the source tree and checked against the SHA-256 values in
`data/sources.json`.

| Identity | Value |
|---|---|
| `jcheng-research` base | `7835e17` |
| `jcheng-system` | `a2282f4` |
| `jcheng-perception` | `cc67941` |
| `jcheng-skills` | `1875c73` |
| `jcheng-benchmark` | `592a00a` |
| G0-R1 attempt register | `sha256:dcbb7209…` |
| G0-R1 ground-truth audit | `sha256:c0f33576…` |
| G0-R1 feasibility | `sha256:32d7b3e1…` |
| `verify_insertion` skill | `sha256:14b27ac8…` |
| `traditional.py` provider | `sha256:4a35e653…` |
| `side_depth.py` comparator | workspace file `servo_session/side_depth.py`; `|dy| ≤ 3.0 mm` at `compare()` |
| Frozen episodes | `data/episodes.jsonl` `sha256:0dd554b7…` |
| Frozen constructed cases | `data/constructed.jsonl` `sha256:29550d19…` |
| Source hashes | `data/sources.json` `sha256:274f671b…` |
| Replay payload | `data/replay_results.json` `sha256:b98d9cf6…` |

The full source list, path, byte size and SHA-256 is in `data/sources.json`.

## 2. Frozen set

The inventory was taken before the classifiers were frozen. The set is dated
2026-12-07 and is not changed after the replay.

| Class | Count | Episodes |
|---|---:|---|
| Assessable physical episodes | **6** | 20261201 P01/P03/P04, 20261204 P01, 20261206 P03/P04 |
| — verified positive (`seated`) | **0** | — |
| — verified negative (`not seated`) | **5** | 20261201 P03/P04, 20261204 P01, 20261206 P03/P04 |
| — unknown | **1** | 20261201 P01 |
| Unassessable records | 8 | pick-only, refused-before-insert, partial place |
| Constructed / simulated cases | 12 | 20261205 side states, DTC slot drops, synthetic sequences |

Independent ground-truth labels: **0**. The 2026-12-06 negatives are
convergent (side depth + top image, but the side depth is B's own input);
the 2026-12-01 negatives are operator visual; the 2026-12-04 negative is a
researcher confirmation without a side post.

Dev/holdout: dev = 20261201 P01/P03/P04 + 20261204 P01 (3 negatives, 1
unknown); holdout = 20261206 P03/P04 (2 negatives). The split is
retrospective, not a blind pre-registered holdout. No C threshold was tuned on
the holdout: `|dy| ≤ 3.0 mm` is the existing `side_depth.compare` value and the
window bounds come from the measurement noise.

## 3. Results

### 3.1 Episode-level metrics (exploratory)

| Classifier | False advance | True-success recall | Decision coverage | Negative coverage | Unknown rate | p50 / p95 latency |
|---|---:|---:|---:|---:|---:|---:|
| **A** command completion | **5/5 (100%)** | 0/0 — NOT_ESTIMABLE | 6/6 (100%) | 5/5 (100%) | 0/6 (0%) | 0 ms / 0 ms (n=6) |
| **B** existing `verify_insertion` depth mode | **2/5 (40%)** | 0/0 — NOT_ESTIMABLE | 2/6 (33.3%) | 2/5 (40%) | 4/6 (66.7%) | 6595 ms / 6996 ms (n=2) |
| **C** B + temporal evidence | **0/5 (0%)** | 0/0 — NOT_ESTIMABLE | 4/6 (66.7%) | 4/5 (80%) | 2/6 (33.3%) | 6595 ms / 6996 ms (n=2, 2 missing) |

Denominators: 5 GT-negative episodes, 0 GT-positive episodes, 6 assessable
episodes. The false-advance rate is `success on GT-negative / GT-negative`.
The recall is not estimable because the frozen set has no positive. The
coverage is `(success + failure) / assessable`.

The latency values are **derived from the historical post-retreat
measurement**, not a short-window hardware result: the 2026-12-06 retreats were
6.15 s and 7.04 s (`place_run3/4.log`), plus the four-frame measurement window.
C's configured short window is ≤2000 ms, but the historical measurement starts
after the retreat. The two 2026-12-01 after-release crops have no measurable
release-to-capture latency (n=2 missing). Do not read the 6.6 s p50 as C's
short-window latency.

### 3.2 Paired verdicts

| Episode | GT | A | B | C | C–B change |
|---|---|---|---|---|---|
| 20261201-P01 | unknown | success | unknown | unknown | none (both abstain) |
| 20261201-P03 | failure | success | unknown | **failure** | unknown → failure (post-release association) |
| 20261201-P04 | failure | success | unknown | **failure** | unknown → failure (post-release association) |
| 20261204-P01 | failure | success | unknown | unknown | none (top view ambiguous) |
| 20261206-P03 | failure | success | **success** | **failure** | **false advance removed** (lateral `dy −7.0 mm`) |
| 20261206-P04 | failure | success | **success** | **failure** | **false advance removed** (lateral `dy −6.0 mm`) |

A→B removes three of the five A false advances by abstaining (20261201
P03/P04, 20261204 P01) and leaves the two 2026-12-06 false advances; B→C
removes both remaining false advances and also converts two B abstentions into
correct failures. There are **4 B→C improvements and 0 regressions** on the
frozen set.

### 3.3 Constructed and simulated state logic (not physical rates)

| Case | Class | B | C | What it tests |
|---|---|---|---|---|
| `constructed-side-seated-single` | constructed | success | unknown | one frame is not a window |
| `constructed-side-seated-window` | constructed | success | success | two-frame seated state |
| `constructed-side-rim44` | constructed | failure (rim) | failure | rim band |
| `constructed-side-rim24` | constructed | failure (rim) | failure | rim band |
| `constructed-side-empty` | constructed | failure (empty) | failure | empty slot |
| `sim-slot-center` | simulated | success | success | centred seated drop |
| `sim-slot-offset2mm` | simulated | unknown (over-insert) | failure | 2 mm offset is blocked |
| `sim-demo-chain` | simulated | **success** | **failure** | 1.83 mm height error within ±2 mm but **101 mm lateral** |
| `synthetic-seated-stable` | synthetic | success | success | stable window |
| `synthetic-rebound` | synthetic | success | failure | window rebound |
| `synthetic-stale` | synthetic | success | unknown | 5000 ms window |
| `synthetic-occluded` | synthetic | success | unknown | fragmented/occluded mask |

12/12 B cases and 12/12 C cases match the pre-registered expected labels.
The `sim-demo-chain` case is the cleanest illustration of the mechanism: the
depth-only rule accepts a tray that is 101 mm off in y because its height error
is 1.83 mm, inside the 2 mm tolerance. C's object–target check rejects it.

## 4. What the temporal evidence actually improved

1. **It removed two false advances that B made.** The existing
   `verification.verify_insertion` depth mode checks only height (`|measured −
   expected| ≤ 2 mm`) and reports `lateral_assessed: false`. On 20261206 P03/P04
   the tray bottom was 4.38/4.36 mm against a 4.46 mm reference (0.08/0.10 mm
   error, inside tolerance) but the side-depth lateral displacement was −7.0/
   −6.0 mm. B returned `seated`; C's existing `side_depth.compare` bound
   `|dy| ≤ 3.0 mm` returned `failure`. This is the direct answer to the
   "command completed, tray not seated" question: the single-height
   postcondition is blind to the lateral error, and the lateral term removes
   the false advance.
2. **It converted two B abstentions into correct failures.** The 2026-12-01
   place 1/2 records have no post-release depth measurement. B abstains. C uses
   the after-release top crop with a source-valid `outside_target`
   association and returns `failure`, raising negative coverage from 2/5 to
   4/5.
3. **It kept two genuinely ambiguous episodes unknown.** The 2026-12-01 P01
   overlay is model-to-model and non-identifiable (MVE-0B); the 2026-12-04 top
   view cannot separate seated from on-rim at the available resolution. C
   abstains instead of advancing. This is the intended conservative behaviour.
4. **It did not improve recall.** There are no verified positives, so recall is
   `0/0` and NOT_ESTIMABLE. The constructed seated cases show the state logic,
   not physical recall.
5. **It did not demonstrate a short-window hardware decision.** The historical
   post-release measurement is taken after a 6–7 s retreat, not within the
   2 s design window. The 2026-12-05 two seated captures are 26 minutes apart.
   The 4-frame `post.series` is 133 ms at a nominal 30 Hz, but it starts after
   the retreat and the record has no per-frame timestamp. The short-window
   latency claim is therefore **not measured**; only the window rule is
   exercised on the constructed/synthetic cases.

## 5. Formal status

**INCONCLUSIVE.** The formal confirmatory target is ≥30 independent positives
and ≥30 independent negatives. The frozen set has:

- **0** independent positives (and 0 positives of any kind);
- **5** negatives, of which 0 have an independent label;
- **1** unknown;
- **0** independent human labels;
- no captured sensor timestamp for the post-release observations;
- a retrospective dev/holdout split.

The exploratory result is therefore a **hypothesis**, not a verification
accuracy. C's 0/5 false advance is an encouraging mechanism check, not a
validated rate. The one-sided 95% binomial upper bound for 0/5 is ~45.1%
(`1 − 0.05^(1/5)`); for 0/30 it would be ~9.5% (rule of three). The frozen
sample cannot support a deployment gate.

## 6. Missing evidence and the next collection

The next session must be separately authorized and must add:

| Gap | Required addition |
|---|---|
| Positives | ≥30 independently confirmed seated releases, same cell/tray/target |
| Negatives | ≥30 independently confirmed not-seated releases, including on-rim, skew, wrong-slot and rebound |
| Independent GT | a second observer or a second calibrated view that the classifier does not consume; blind to A/B/C |
| Timestamps | captured sensor time (not file mtime) for every frame; clock domain recorded |
| Short window | a 10–30 Hz post-release sequence covering at least the first 2 s after release |
| Lateral truth | top + side/depth at ≤2 mm, with the calibration version pinned |
| 20261201 P01 | the overlay generator and an independent view; or keep it unknown |
| 20261204 P01 | a side/depth post; the top view alone is non-identifiable |
| Generalization | a second object/pose family and, if claimed, a second operator/cell |

The 2026-12-06 `post.series` already gives a four-frame 133 ms window and a
bottom sigma of 0.22/0.24 mm; the missing piece is to start that capture at
release, not after the retreat. The 2026-12-01 crops show the right failure
mode but were captured after the run, so they cannot measure a rebound.

## 7. Reproduction

```bash
cd experiments/20261207-evovla-stage-evidence
python3 replay.py --self-test
python3 replay.py \
  --episodes data/episodes.jsonl \
  --constructed data/constructed.jsonl \
  --json data/replay_results.json \
  --markdown data/replay_summary.md
```

To rebuild the manifests from the evidence tree:

```bash
JCHENG_ROOT=/path/to/jcheng-robotics \
  python3 tools/build_manifest.py --root "$JCHENG_ROOT" --out data
```

The rebuild fails if any source file is missing; it never invents a value.
`bash scripts/check_repo_gate.sh` at the repository root is the repository
gate. The experiment has no runtime, gateway, DDS or calibration side effect.

## 8. Boundary

This result is a historical replay on one PiPER X cell, one tray geometry, one
operator and one target. It does not authorize motion, does not validate
`verification.verify_insertion`, and does not support a supermarket,
ore-sorting or visual-scoring promotion decision. Those decisions wait for the
independent collection in §6 and a separate review.
