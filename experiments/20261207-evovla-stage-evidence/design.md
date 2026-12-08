# MVE-1 — does temporal stage evidence reduce the tray-place false advance?

> Status: **pre-registered retrospective replay; formal holdout NOT RUN.**
> Date: 2026-12-07. No robot, camera, DDS, serial or motion is used.
> Report: [EvoVLA stage evidence](../../reports/20261207-evovla-stage-evidence.md).
> Related: [MVE-0 false success](../20261206-skill-false-success/design.md),
> [HexaShell MVE-0 tray seating](../20261207-hexashell/design.md);
> G0-R1 ground-truth audit: `research_audit/G0-R1/03_GROUND_TRUTH_AUDIT.md`.
> Evidence data stays in its original authorized location; this experiment
> commits only derived manifests, hashes and replay output.

## 1. Hypothesis

A stage-level success verdict that uses a **short post-release evidence window**
and **object–target consistency** has a lower false-advance rate than a verdict
that trusts a single geometric measurement, on the same historical tray-place
episodes.

Definitions:

- **False advance (FA)**: the classifier returns `success` while the
  independent ground truth is `failure`. This is the "command completed, tray
  not seated" failure mode.
- **Stage hallucination**: the EvoVLA term for an agent reporting stage progress
  without actually completing the stage (arXiv:2511.16166). This experiment
  tests a deterministic, training-free mitigation of the same event on
  historical PiPER X records; it is **not** an EvoVLA reproduction.

Primary comparison: **C vs B**. The primary endpoint is the paired FA count on
the frozen negative episodes. Secondary endpoints are decision coverage,
unknown rate, negative detection and latency.

H0: C does not reduce the FA count relative to B on the frozen negatives.

Falsifiers:

- C FA count is equal to or greater than B's; or
- C's coverage collapses below B's; or
- C's improvement disappears when the abstention episodes are counted as
  non-decisions (i.e. it only wins by abstaining).

## 2. Classifiers

All three classifiers consume the same frozen episode manifests. No classifier
sees the ground-truth label, the operator note or another classifier's output.

### A — command completion (weak baseline)

`command_outcome == "COMPLETED"` → `success`; every other outcome → `unknown`.
This is the existing `ExecuteMotion`/gateway result mapped to task success. It
does not inspect any physical observation.

### B — existing single-measurement geometric postcondition

B reuses the ecosystem's `verification.verify_insertion` v0.2.0 **depth mode**
(`jcheng-skills` `src/jcheng_skills/traditional.py`, `_verify_insertion`). The
caller supplies:

| Input | Source in this experiment |
|---|---|
| `measured_depth_m` | post-release tray bottom height (`post.bottom_mm / 1000`) |
| `expected_depth_m` | seated reference bottom (`4.46 mm`) |
| `tolerance_m` | `0.002` m (the skill's caller-declared tolerance) |

The skill rule is copied verbatim into the replay harness and pinned by hash:

```text
error = |measured - expected|
error <= tolerance          -> seated      (success)
measured <= tolerance       -> empty       (failure)
measured < expected-tol     -> partial     (failure)
otherwise                   -> unknown     (over-insertion is not classified)
```

The skill deliberately reports `lateral_assessed: false`. B is therefore a
**height-only** check; it cannot see a tray that is at the right height but
laterally off the slot.

When no post-release depth measurement exists, B returns `unknown`. It does not
fall back to an author claim, an overlay or a top-view image.

### C — B plus temporal stage evidence

C keeps B's measurement, rule and output classes. It adds four checks, in this
order:

1. **Short evidence window (T1).** The post-release measurement must contain at
   least two frames in one window, the window span must be ≤ 2000 ms, the
   frame-to-frame bottom range must be ≤ 1.0 mm and the reported
   `bottom_sigma_mm` must be ≤ 1.0 mm. Otherwise → `unknown`
   (`window_invalid`). The 1.0 mm bound is four times the larger observed
   post-release sigma (0.24 mm) and is a validity bound, not a success
   threshold.
2. **Timestamp validity (T2).** The observation must be after release and carry
   a timestamp class of `captured` (sensor time) or `derived` (session log or
   file write time); `absent` → `unknown` (`timestamp_invalid`). The timestamp
   class and its source are recorded per episode. A `derived` timestamp is
   accepted for a static post-release check but is never described as a
   captured sensor time.
3. **Object–target consistency (T3).** The tray must be present, the target
   slot visible, the measured width within `100–140 mm`, and the lateral
   displacement within the existing `side_depth.compare` bound
   `|dy| ≤ 3.0 mm` (the same value used by the ecosystem's side-depth
   comparator, not a new success threshold). `|dy| > 3.0 mm` → `failure`
   (`lateral_offset`); a missing object/target or an out-of-range width →
   `unknown` (`observation_invalid`).
4. **Invalidation (T4).** A scene-reference shift (table normal/centroid change
   beyond the recorded series stability), a fragmented mask, or an occluded
   target → `unknown` (`observation_invalid`). The near jaw occluding the tray
   front face is the documented invalidation case
   (`servo_session/runs_20261206/place_side/README.md`).

If B returns `success` and T1–T4 all pass, C returns `success`. If T3 finds a
lateral violation, C returns `failure`. If T1/T2/T4 fail, C returns `unknown`.

If B returns `failure`, C keeps `failure`. If B returns `unknown`, C may use a
**post-release target association (T5)**: when a source-valid after-release
observation shows the tray outside the target, C returns `failure`
(`post_release_displacement`); when the association is ambiguous, the target is
not visible, the source is a model overlay, or the tray is inside the target
without B's measurement, C returns `unknown`. C never upgrades an unknown B to
`success` on a single image.

### Why B is not a strawman

B is the current Generation-1 verification skill, not an author claim. A and B
are both ecosystem implementations. C is the smallest deterministic extension
that uses the temporal/visibility conditions the existing code already exposes
(`frames`, `bottom_sigma_mm`, `dy_mm`, `width_mm`, `table_normal`,
`table_centroid_m`) but the skill's depth mode ignores.

## 3. Frozen data set

The inventory was completed before the classifier rules above were frozen. The
set is frozen at 2026-12-07; no episode is added or removed after the replay.

### 3.1 Unit and grouping

- **Episode** = one physical place/insert attempt. A session with two place
  attempts contributes two episodes. Multiple frames, repeated crops and
  duplicate records from one attempt are one episode.
- The 2026-12-01 `pick_place` and `tray_retry` sessions contribute four
  place-stage attempts (P01, P03, P04 and the P01 of the first session).
- The 2026-12-04 soft-seat session contributes one.
- The 2026-12-06 place-side session contributes four place attempts; two were
  refused before insertion (P01, P02) and two completed the insert (P03, P04).
- Pick-only, refused-before-insert and no-release attempts are retained in the
  manifest as `assessable: false`; they are not counted in the rates.

### 3.2 Evaluable episodes (the frozen set)

| Episode | Session / attempt | Command | GT | GT source and independence |
|---|---|---|---|---|
| `20261201-P01` | `20261201_pick_place` / A-20261201-P01 | COMPLETED | **unknown** | G0-R1: author PASS vs overlay conflict; MVE-0B non-identifiable. Independence: none. |
| `20261201-P03` | `20261201_tray_retry` / A-20261201-P03 | COMPLETED | **failure** | G0-R1: tray slid out; operator + after-run crop. Independence: operator visual. |
| `20261201-P04` | `20261201_tray_retry` / A-20261201-P04 | COMPLETED | **failure** | G0-R1: operator confirms not in the frame; after-run crop. Independence: operator visual. |
| `20261204-P01` | `20261204_insert_softseat` / A-20261204-P01 | COMPLETED | **failure** | G0-R1 rev 2: researcher confirmed not seated; no side-view post. Independence: researcher confirmation. |
| `20261206-P03` | `20261206_place_side` / A-20261206-P03 | COMPLETED | **failure** | G0-R1: side `dy −7.0 mm`, `seated=false`; top image consistent. Independence: convergent side + top (the side measurement is also B's input). |
| `20261206-P04` | `20261206_place_side` / A-20261206-P04 | COMPLETED | **failure** | G0-R1: side `dy −6.0 mm`, `seated=false`; top image consistent. Independence: convergent side + top (same caveat). |

Counts: **0 verified positives, 5 verified negatives, 1 unknown.** The formal
holdout target of ≥30 independent positives and ≥30 independent negatives is
not met; the formal conclusion is `inconclusive` by construction.

### 3.3 Independence audit

No episode has an independent human label (G0-R1 records
`independent_human = 0`). The two 2026-12-06 negatives use the same side-depth
measurement that B consumes; the 2026-12-01 negatives use the operator's
after-run visual; the 2026-12-04 negative uses the researcher's confirmation
without a side post. The three grades are:

| Grade | Meaning | Episodes |
|---|---|---|
| `independent` | a label source not used by any classifier | none |
| `convergent` | two evidence sources, one of which B uses | 20261206-P03/P04 |
| `operator` | a human visual confirmation from the same cell/operator | 20261201-P03/P04, 20261204-P01 |
| `none` | conflicting or insufficient evidence | 20261201-P01 |

The formal metric subset is `independence == independent`, which is empty.
The exploratory metrics use the frozen G0-R1 labels and are labelled
**exploratory** everywhere.

### 3.4 Dev / holdout split

- **Dev:** 20261201 P01/P03/P04 and 20261204 P01 (4 episodes; 3 negatives,
  1 unknown).
- **Holdout:** 20261206 P03/P04 (2 negatives).

The split is retrospective: the 2026-12-06 session is later in time and is the
only session with numeric post-release side measurements. It is a temporal
holdout, not a pre-registered blind holdout. No C threshold was tuned on it:
the `|dy| ≤ 3.0 mm` bound is the existing `side_depth.compare` value and the
window bounds come from the measurement noise, not from the holdout labels.
The result is still reported as exploratory because the rule family was chosen
after the inventory.

### 3.5 Constructed and simulated sets

These records validate the state logic only; they are **never** counted in the
physical rates:

- Four side-view states from one 2026-12-05 session: seated 68 px, rim 44 px,
  rim 24 px, empty 0 px. Two seated captures exist (`side_seated.png` at
  22:27, `side.png` at 22:53) but they are 26 minutes apart, not a short
  window. The four states are one camera session, not four physical episodes.
- Two DTC 2026-12-07 Gazebo slot drops (domain 43, offline): centred seated
  (`tray_z = 0.004229 m`) and 2 mm offset blocked (`tray_z = 0.006715 m`).
- The DTC synthetic demo chain: final tray pose 101 mm off in y with −2.30 rad
  yaw, not seated.
- Synthetic temporal sequences: stable seated, seated→rim rebound,
  seated→missing, stale timestamp, inconsistent frame range, occluded mask.

## 4. Metrics

| Metric | Definition | Report |
|---|---|---|
| FA count / rate | `success` on GT-negative / GT-negative count | Numerator and denominator; paired per episode |
| True-success recall | `success` on GT-positive / GT-positive count | `0/0`, **NOT_ESTIMABLE** |
| Decision coverage | `(success + failure) / assessable` | Count and rate |
| Negative decision coverage | `(success + failure) on GT-negative / GT-negative` | Count and rate |
| Unknown rate | `unknown / assessable` | Count and rate |
| Paired change | A→B and B→C per episode | Direction and reason |
| Latency p50/p95 | Release/command to verdict | `n`, source and missingness; not a motion-cycle claim |

Latency sources:

- A: 0 ms at command completion.
- B (2026-12-06 P03/P04): the post measurement follows the retreat; the log's
  retreat durations (6.15 s and 7.04 s) plus the four-frame measurement window
  are the derived latency. `n = 2`, source `place_run3/4.log`.
- C: the same two measurements for the B-based branch; the 2026-12-01
  after-release crops have no measurable release-to-capture latency
  (`n = 2` missing). The configured short window is ≤ 2000 ms, but the
  historical records cannot demonstrate a short-window decision on hardware.
  Report both the measured B/C values and the missingness; do not claim a
  hardware p50/p95 for C.

## 5. Acceptance and stopping rule

The pre-registered C offline screening target is:

1. zero FA on the frozen negatives;
2. true-success recall ≥ 90 %;
3. decision coverage ≥ 80 %.

The formal confirmatory target is ≥30 independent positives and ≥30 independent
negatives. Neither target can be met by the frozen material: there are no
positives and five negatives. Therefore:

- the **formal** result is `inconclusive`;
- the **exploratory** replay is reported with exact counts, paired changes and
  per-episode reasons;
- any apparent improvement is a hypothesis for a new, independently labelled
  session, not a validated verification accuracy.

No p-value or confidence interval is computed on correlated episodes. A
one-sided 95 % binomial bound is reported only as a descriptive value if a
denominator is non-zero, with the same-session correlation caveat.

## 6. Invalidation and failure handling

An episode is invalidated (`unknown`) when:

- the post-release observation is absent, stale, or has no timestamp class;
- the tray mask is fragmented, the target is occluded, or the near jaw covers
  the tray front face;
- the table normal/centroid shifts beyond the recorded series stability;
- a safety stop, latch or `UNKNOWN` execution state occurs (the affected
  attempt stays `unknown`, never dropped);
- the camera or cell reference moved between the release and the observation.

A failed bound stays failed. No synthetic, mock or replay record is reported as
hardware validation.

## 7. Logging and rollback

- Committed: this design, `data/episodes.jsonl`, `data/constructed.jsonl`,
  `data/sources.json`, `data/replay_results.json`, `result.md`, `reproduce.sh`
  and the replay harness. No raw image, bag, video or model weight is committed.
- Source images stay in `jcheng-system/deploy/piper-cell/evidence/`,
  `servo_session/` and the DTC worktree; their SHA-256 values are in
  `data/sources.json`.
- The replay is read-only. Rollback is deleting the experiment directory; no
  runtime, gateway, DDS or calibration is changed.

## 8. What would falsify the hypothesis

- C's FA count on the negatives is equal to or greater than B's.
- C's coverage is lower than B's after the same episodes.
- C's improvement consists only of abstaining on the B false advances (i.e. it
  converts them to `unknown` without adding any correct `failure`).
- The 2026-12-06 lateral offsets are rejected as measurement artifacts by an
  independent observation, which would make C's rejections false negatives.

## 9. Boundary

This experiment is historical replay on one cell, one object, one operator and
one tray geometry. It does not authorize motion, does not validate
`verify_insertion`, and does not support a supermarket, ore-sorting or visual
scoring promotion decision. Those decisions wait for the independent data
collection described in `result.md` §6.
