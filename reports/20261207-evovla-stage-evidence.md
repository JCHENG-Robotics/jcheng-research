# EvoVLA stage evidence — can temporal verification reduce the tray-place false advance?

> Report status: **draft; review pending.** Date: 2026-12-07.
> Author: ZCode research session. Reviewer: pending.
> Decision this informs: whether the deterministic stage-evidence gate is ready
> to be added to the PiPER X verification path and whether any supermarket,
> ore-sorting or visual-scoring promotion can be considered.
> Research boundary: existing records, offline replay and one simulation
> worktree only. No robot session, no camera, no DDS, no motion. One working
> session; no independent human reviewer.
>
> Follow-up (2026-12-07): the three-group split and invalid-input guards are in
> [`result_followup.md`](../experiments/20261207-evovla-stage-evidence/result_followup.md).
> On the six historical episodes, spatial evidence alone reproduces every
> original C verdict (4/6 changed by spatial, 0/6 by temporal); the three
> invalid inputs (missing `dy`, NaN `dy`, negative window) now return
> `unknown`. The original result snapshot is at commit `1cfd999`.
>
> MVE-2 offline preparation (2026-12-07): the collection-record importer and
> end-to-end entry are `tools/mve2_import.py` and `tools/mve2_run.py`. Three
> constructed cases pass: stable seated → B/S/T success; missing release →
> temporal `unknown` (`release_time_missing`); rebound → B/S success, temporal
> failure (`rebound_in_window`). See
> [`result_mve2.md`](../experiments/20261207-evovla-stage-evidence/result_mve2.md).
> No hardware.
>
> Pre-collection hardening (2026-12-08): capture time sources, traceable
> clock-domain conversions, side-depth calibration, per-frame depth sequences
> and duplicate `episode_id` are now validated; formal statistics use only
> real + independent + valid trials, and constructed/fixture records are
> reported separately. Three constructed cases pass 3/3 and the mixed
> denominator fixture 19/19. See
> [`result_mve2_precollection.md`](../experiments/20261207-evovla-stage-evidence/result_mve2_precollection.md).
>
> First pre-collection export (2026-12-08): the gateway GRIPPER event (target
> 0.0995 m, feedback 99.2 mm, **no receipt timestamp**) and the recorded
> Orbbec/D435i sources are exported into one complete record, one missing-clock
> record and one side host-read record. Complete: valid/B/S/T success; missing
> clock: `clock_domain_mismatch`/T unknown; side host-read:
> `side_time_source_not_captured`/T unknown. A blind packet with the same
> `episode_id` carries no candidate data or labels. See
> [`result_precollection_export.md`](../experiments/20261207-evovla-stage-evidence/result_precollection_export.md).
> No hardware.
>
> Acquisition wiring (2026-12-08): `capture_precollection.py` adds
> plan/replay/live modes over the existing gateway, read-only `0x2A8` feedback
> and camera capture entries. The constructed export is fixture-locked: a
> real/independent manifest still exports as constructed and contributes
> `formal_eligible=0`. The live-shaped replay record keeps the side depth on
> `host_read`, so its temporal verdict stays `unknown`; the blind packet merge
> verifies frame hashes and candidate/blind separation. See
> [`result_acquisition_wiring.md`](../experiments/20261207-evovla-stage-evidence/result_acquisition_wiring.md).
> No hardware was run.

## 01. Executive Summary

EvoVLA's **stage hallucination** — reporting stage progress without completing
the stage — is the same event the PiPER X tray cell recorded on 2026-12-01: the
place commands returned `COMPLETED` and the tray was not seated. This report
tests a **deterministic, training-free stage-evidence gate** on the historical
records. It is not an EvoVLA reproduction: EvoVLA learns a stage-aligned reward
with hard negatives; this experiment adds a short evidence window and
object–target consistency to the existing geometric verifier.

The formal result is **INCONCLUSIVE**. The frozen corpus has **0 verified
positives, 5 verified negatives and 1 unknown**; **0** labels are independent of
the classifier. The 30/30 confirmatory target is not met, so no verification
accuracy, recall or deployment rate can be claimed. **(A for the corpus
counts; D for any generalisation.)**

The exploratory replay is still informative. On the same six assessable
episodes:

| Classifier | False advance | Negative coverage | Overall coverage |
|---|---:|---:|---:|
| A — command `COMPLETED` | **5/5 (100%)** | 5/5 | 6/6 |
| B — existing `verify_insertion` depth mode | **2/5 (40%)** | 2/5 | 2/6 |
| C — B + temporal evidence | **0/5 (0%)** | **4/5 (80%)** | **4/6 (66.7%)** |

C removes both B false advances and converts two B abstentions into correct
failures, with 0 regressions on the frozen set. The mechanism is concrete: the
existing depth mode checks only height (`|measured − expected| ≤ 2 mm`) and
reports `lateral_assessed: false`; on 2026-12-06 P03/P04 the height error was
0.08/0.10 mm but the side-depth lateral displacement was −7.0/−6.0 mm. The
existing `side_depth.compare` bound `|dy| ≤ 3.0 mm` rejects both. The same
mechanism appears in the DTC simulation: a 101 mm lateral offset with a 1.83 mm
height error is accepted by B and rejected by C. **(B for the replay result;
C for the causal mechanism; not a hardware validation.)**

A same-day follow-up separates the spatial and temporal additions:
**B+spatial** reproduces all six original C verdicts (4/6 changed by spatial,
0/6 by temporal). The temporal group's value on this corpus is the
invalid-window/timestamp/occlusion gate, not an additional historical
detection. The normal seated path and the valid lateral over-threshold path
are unchanged. See
[`result_followup.md`](../experiments/20261207-evovla-stage-evidence/result_followup.md).

The main risk is the evidence gap, not the rule: the corpus has no independent
positive, the 2026-12-06 ground truth uses B's own side measurement, and the
post-release capture is taken after a 6–7 s retreat, not in a short window.
The next step is a separately authorized collection with independent labels,
captured timestamps and a 10–30 Hz post-release window. Until then, the
supermarket, ore-sorting and visual-scoring promotion decisions stay open.

## 02. Research Questions

The owner's question: can temporal evidence reduce the "command completed but
the tray is not seated" misjudgement, using the PiPER X lazy-tray historical
replay?

Sub-questions:

1. What is a physical episode, and how many independent positives/negatives
   does the historical corpus actually contain?
2. Does a deterministic temporal gate reduce the false-advance count relative
   to (A) command completion and (B) the existing single-measurement geometric
   verifier?
3. Does it preserve decision coverage, or does it only win by abstaining?
4. What is the measured/derivable latency, and can a short-window claim be
   supported by these records?
5. What evidence is missing before any promotion decision?

Constraints: existing records only; no hardware authorization; no new DDS,
device or motion path; public research repository; no raw bags, images or model
weights in git; one session.

## 03. Current System Analysis

The relevant execution and verification path is:

| Layer | Current behaviour | Evidence |
|---|---|---|
| PiPER X gateway | `ExecuteMotion` is the only motion origin; the place sequence is open-loop over the slot target. | `jcheng-system` `deploy/piper-cell/evidence/20261201_tray_retry_pick_place/README.md`; 2026-12-06 logs. |
| Generation-1 skill | `verification.verify_insertion` v0.2.0 consumes a caller-supplied depth or side-contour measurement. Depth mode: seated if `|measured − expected| ≤ tolerance`; empty/partial otherwise; over-insertion unknown. Side-contour mode: seated ≥54 px drop, empty ≤15 px, rim between. It reports `lateral_assessed: false`. | `jcheng-skills/skills/verification/verify_insertion.yaml`; `src/jcheng_skills/traditional.py:231`. |
| Side-depth comparator | `seated = |dz| ≤ 2.0 mm and |dy| ≤ 3.0 mm`; the same comparator produces the pre-insert correction. | `servo_session/side_depth.py:262` `compare()`. |
| Side-view checker | `side_slot_check.py` has down (`drop ≥ 0.8 × ref`), centred (`|Δcentre| ≤ 1 mm`) and width (`|Δwidth| ≤ 2 mm`) checks. | `servo_session/side_slot_check.py`; `side_ref.json`. |
| Replay corpus | Four `verify_insertion` side records (seated 68 px, rim 44/24 px, empty 0 px) from one 2026-12-05 session; the replay benchmark matches 8/8 with no threshold. | `jcheng-skills/replay/records/rec.insertion.side-*.yaml`; `jcheng-benchmark/evidence/benchmark_20261206_skill_replay/`. |
| Ground truth | G0-R1: 0 verified success, 8 verified failure, 2 unknown, 4 unassessable over 14 attempts; no independent human. | `research_audit/G0-R1/03_GROUND_TRUTH_AUDIT.md`. |

The 2026-12-06 session is the clearest historical signal. Four place runs
were attempted: runs 1–2 were refused before insertion because the side view
did not look like the held tray (run 1) or the tray mask was 0 px (run 2);
runs 3–4 completed the insert and the retreat, and the post side view reported
`dy −7.0/−6.0 mm`, `bottom 4.38/4.36 mm` against a `4.46 mm` reference and
`seated=false`. The `verify_insertion` depth mode would accept both because the
height error is ≤2 mm; the lateral error is outside the existing `|dy| ≤ 3 mm`
bound. This is the gap C targets.

## 04. Research Methodology

- Read the ecosystem root and `jcheng-research` protocols, then the G0, G0-R1,
  G1-FEAS, MVE-0A/B and MVR-A1 archives.
- Read the current `jcheng-skills` Generation-1 definitions, providers, replay
  records and benchmark suite; read `jcheng-perception` side-view docs and
  `servo_session` scripts; read the `jcheng-system` tray evidence READMEs and
  session JSONs.
- Searched for the EvoVLA primary source; read the arXiv abstract and the
  repository README, not the full paper or code.
- Inventoried every place/insert record before freezing the six assessable
  episodes; grouped frames, crops and repeated records by physical attempt.
- Pre-registered A/B/C and the metric definitions in
  `experiments/20261207-evovla-stage-evidence/design.md`, then ran the replay.
- Used the constructed 2026-12-05 side states, the DTC 2026-12-07 Gazebo slot
  drops and synthetic sequences only for state logic, separately from the
  physical rates.

What was read in full: the local evidence files and source code cited in §03
and §06. What was read only in summary: the EvoVLA abstract and repository
README; the HXM/HXE reports are related work, not a primary source here. No
external paper was used to set a threshold.

## 05. Literature Review

### EvoVLA (arXiv:2511.16166)

The paper targets long-horizon VLA manipulation and names **stage
hallucination**: the agent exploits coarse evaluation signals to report high
progress without completing the stage. Its three components are a stage-aligned
reward (triplet contrastive learning with Gemini-generated hard negatives), a
pose-based object exploration that uses relative object–gripper pose rather
than raw pixels, and a long-horizon memory with selective context and gated
fusion. It introduces a Hallucination Rate metric and reports, in the authors'
protocol, 69.2% simulated success (+10.2 points over OpenVLA-OFT), a reduction
of stage hallucination from 38.5% to 14.8%, and 54.6% real-robot success
(+11 points). The repository is MIT-licensed, releases training/evaluation code
and external pre-trained weights, and uses a Gemini teacher for hard negatives.
**(B: abstract + repository README; the full paper, code, weights and
protocol were not reproduced.)**

The transfer question is not "is EvoVLA better?" — this experiment cannot run
EvoVLA's training pipeline, and its benchmark and robot are different. The
transferable idea is narrower: a stage verdict should consume **stage-aligned
evidence**, not a coarse completion signal. This experiment tests the simplest
deterministic version of that idea on the PiPER tray records. It is not a
baseline for EvoVLA and must not be cited as a reproduction.

### Related ecosystem work

- **HexaShell MVE-0 tray seating** (`experiments/20261207-hexashell/design.md`)
  pre-registers a release-after observation with calibrated slot/tray alignment,
  visibility and time-quality conditions; it is designed, not run. This
  experiment is a historical-replay implementation of a related idea, with a
  stricter A/B/C split: B is the existing depth-only skill, C is the
  release-after/temporal gate.
- **MVE-0 false success** (`experiments/20261206-skill-false-success/design.md`)
  pre-registers the command-vs-independent-physical comparison; it is designed,
  not run. This experiment supplies the first historical replay but not the
  independent sample that MVE-0 requires.
- **G0-R1 / MVE-0B** establish the ground-truth and identifiability limits: no
  independent human, the top-view overlay is model-to-model, and the P01 case
  is non-identifiable. These limits carry into this report.

## 06. Repository Investigation

### `jcheng-skills`

- `skills/verification/verify_insertion.yaml` v0.2.0: depth and side-contour
  modes; `lateral_assessed: false`; `max_age_ms: 500`; `verification_policy:
  provider`. The skill is a measurement consumer, not a motion authority.
- `src/jcheng_skills/traditional.py:231` `_verify_insertion`: the depth branch
  returns `seated` when `error <= tolerance`, `empty` when `measured <=
  tolerance`, `partial_insertion` when `measured < expected − tolerance`, and
  `unknown` for over-insertion. The side-contour branch returns `seated` for
  `drop >= seated_min`, `empty` for `drop <= empty_max`, and `rim_blocked`
  otherwise.
- `replay/records/rec.insertion.side-*.yaml`: four records from one 2026-12-05
  session. They are replay evidence, not four independent trials. The
  `side-seated` record is the only recorded `physical: verified` insertion in
  that set; it is a hand-seated/staged state, not a robot release.
- `tests/test_traditional.py`, `tests/test_replay.py`: the provider and replay
  paths are tested offline; these tests do not cover lateral offset.

### `jcheng-benchmark`

- `benchmarks/suites/skill-replay-agreement-v1.yaml` and
  `evidence/benchmark_20261206_skill_replay/`: 8 samples, 3 trial groups, 8/8
  classification match, no threshold, result `inconclusive`. The suite
  measures classification agreement, not a physical success rate.

### `jcheng-perception` / `servo_session`

- `side_slot_check.py` implements the down/centred/width checks against an
  empty-slot reference; the 2026-12-05 `side_ref.json` records seated 68 px,
  rim 44/24 px and empty 0 px. The centre check is ±1 mm and the width check is
  ±2 mm, but the Generation-1 skill's side-contour mode only consumes the drop;
  it does not expose `centred` or `width` (`lateral_assessed: false`).
- `side_depth.py:262` `compare()` is the D435i depth comparator used on
  2026-12-06. It has the lateral `|dy| ≤ 3.0 mm` and height `|dz| ≤ 2.0 mm`
  bounds. The skill's depth mode does not consume `dy`.
- `servo_session/job_place_side.py` runs the pre-insert corrections and the
  post measurement. Its logs are the source of the 2026-12-06 values.

### `jcheng-system`

- `deploy/piper-cell/evidence/20261201_pick_place/README.md`: the one
  author-reported success; G0-R1/MVE-0B downgraded it to unknown because the
  overlay is model-to-model and the on-rim counterfactual is compatible with
  the image.
- `deploy/piper-cell/evidence/20261201_tray_retry_pick_place/README.md`: place
  1 and place 2 all `COMPLETED`; the tray slid out; the operator confirms not
  seated. This is the strongest "command completed, not seated" record.
- `deploy/piper-cell/evidence/20261204_insert_softseat/run3_report.json`: soft
  seat 4/4 `COMPLETED`, no contact retreat, no side-view post; the researcher
  confirmed not seated on 2026-12-07.

### DTC simulation (domain 43)

`slot_drop_center` (centred, `tray_z 0.004229`, seated) and
`slot_drop_offset2mm` (`tray_z 0.006715`, blocked) are Gazebo drop tests, not
robot motions. `demo_chain` is a synthetic IK chain; its final tray pose is
101 mm off in y with −2.30 rad yaw. They exercise the state logic only.

## 07. Comparative Analysis

| Question | A | B | C |
|---|---|---|---|
| Input | command outcome | one post-release geometric measurement | B + window, timestamp, object–target, invalidation |
| False advance on the 5 negatives | 5/5 | 2/5 | **0/5** |
| Negative coverage | 5/5 | 2/5 | **4/5** |
| Overall coverage | 6/6 | 2/6 | **4/6** |
| Unknown on the 6 assessable | 0/6 | 4/6 | **2/6** |
| Recall | not estimable | not estimable | not estimable |
| Latency | 0 ms | 6.6 s p50 (post-retreat) | 6.6 s p50 (post-retreat; 2 missing) |
| Main failure | execution ≠ physical | height-only; lateral blind | abstains on ambiguous top views |

C vs B on the same episodes: `+2` false advances removed, `+2` correct
failures, `+2` coverage, `+2` fewer unknowns, 0 regressions. The improvement is
not "C is a better classifier" in a statistical sense; it is a **paired
mechanism check** on five negatives.

The EvoVLA comparison is not direct: EvoVLA's SAR is a learned reward trained
with hard negatives; C is a deterministic gate using an existing measurement.
EvoVLA reports a Hallucination Rate on its own benchmark; C reports counts on
one cell's historical tray attempts. Neither result validates the other. The
shared conclusion is qualitative: a coarse completion signal is not a stage
outcome, and stage-aligned evidence is necessary.

## 08. Critical Findings

1. **The existing depth mode is lateral-blind.** It accepts both 2026-12-06
   failures because the height error is ≤0.10 mm; the lateral error is −6/−7
   mm. The DTC synthetic chain reproduces the same pattern at 101 mm lateral
   and 1.83 mm height. This is the strongest finding. **(B)**
2. **The existing side-contour mode is also lateral-blind.** It checks the
   drop band and reports `lateral_assessed: false`; the underlying
   `side_slot_check.py` has a centre check that the skill does not expose.
   **(A for the code; C for the design implication.)**
3. **A does not survive the historical data.** 5/5 known negatives were
   `COMPLETED`. The command completion is a necessary execution signal, not a
   stage outcome. **(A)**
4. **The formal corpus is empty of positives and independent labels.** The
   apparent C improvement cannot be turned into a rate. **(A)**
5. **The 2026-12-06 ground truth is convergent, not independent.** The side
   measurement is B's input; the top image is a second view but coarse. **(A)**
6. **No short-window hardware evidence exists.** The post measurement follows a
   6–7 s retreat; the 2026-12-05 seated captures are 26 minutes apart. C's
   ≤2 s window is exercised only on synthetic/constructed cases. **(A)**
7. **The 2026-12-01 P01 overlay is not an independent measurement.** MVE-0B
   found H1/H2 non-identifiable; C correctly abstains. **(A)**
8. **The 2026-12-04 top view cannot resolve seated vs on-rim.** MVE-0B's 2 px
   difference vs 10–12 px feature ambiguity; C correctly abstains. **(A)**

What would change the conclusion: an independent labelled positive/negative
set with captured timestamps and a short post-release window, showing C's
false-advance rate is still 0 and its recall is ≥90% at ≥80% coverage. A
second operator/cell/object would test generalisation. A demonstration that
the 2026-12-06 lateral offsets were measurement artifacts would make C's
rejections false negatives.

## 09. Engineering Applicability

- **Fit:** C is a verification-path change, not a motion-path change. It can
  live in the skill provider or the caller that already supplies the
  measurement. `jcheng-system` keeps `ExecuteMotion`, the lease and the stop
  latch; no new motion authority is introduced.
- **Effort:** low for the rule (the lateral bound and the window fields already
  exist), medium for the evidence: a source-valid after-release observation, a
  timestamp class, and a calibrated side/depth view. The expensive part is
  the independent data collection, not the code.
- **Hardware/compute:** CPU-only, standard library in the replay; the
  production path would consume the existing side-depth frames and metadata.
  No GPU.
- **Risk:** the `|dy| ≤ 3 mm` bound is an existing comparator value, not a
  validated seating tolerance; the side-depth mask fragments under near-jaw
  occlusion (2026-12-06 run 1/2 refused, run 4 width 116.4 mm stable but the
  README documents 115→55–100 mm fragmentation in an earlier run). A false
  rejection is possible when the lateral measurement is biased; C returns
  unknown rather than motion, so the safety risk is bounded but availability
  drops.
- **Rollback:** keep the depth-only path as a fallback; C is an additional
  gate, not a replacement for the stop latch. The experiment itself has no
  runtime side effect.
- **Maintenance:** the window/timestamp rules need a clock-domain contract;
  the current records use file mtime and session finish times, which is
  insufficient for a production claim.

## 10. Recommended Approach

**Recommended (candidate, not accepted):** add the lateral/object-target check
to the verification path before the next promotion review:

1. Consume the existing `side_depth.compare` `dy` (or the `side_slot_check`
   centre/width checks) in the same verification result as the depth drop.
2. Require a source-valid, after-release observation with a timestamp class;
   return `unknown` when the observation is a model overlay, a single
   ambiguous top view, stale, or occluded.
3. Require at least two frames in a short window for a `seated` verdict; keep
   the existing `verify_insertion` depth/side rules unchanged.
4. Keep A (`COMPLETED`) out of the success gate.

**Alternatives:** (a) use the side-contour mode with the `side_slot_check`
centre/width checks when a side view is available; (b) use a second calibrated
view or an independent observer for the GT, not for the online verdict; (c)
defer the code change until the independent collection confirms the mechanism.

**Rejected:** using the top overlay as a success gate (model-to-model,
non-identifiable); using the depth mode alone (lateral-blind); treating the
four 2026-12-05 side frames as four independent trials; using the 2026-12-06
ground truth as an independent label; promoting C on the current 0/5 result;
any supermarket/ore-sorting/visual-scoring promotion before the 30/30
collection.

## 11. Experimental Design

MVE-1 is in
[`experiments/20261207-evovla-stage-evidence/`](../experiments/20261207-evovla-stage-evidence/):
pre-registered A/B/C, frozen six-episode set, 12 constructed/simulated cases,
deterministic replay, exact counts and paired changes. It has been **run** as
an exploratory replay; the formal holdout is **inconclusive**. The design,
data manifest, source hashes, replay result and reproduce command are in that
directory. No new hardware session is authorized by this report.

The next confirmatory experiment is the collection in `result.md` §6:
≥30 independent positives and ≥30 independent negatives, independent labels,
captured timestamps, a 10–30 Hz post-release window and a pinned calibration.
It must be pre-registered before the session and must not reuse the current
thresholds as a tuning set.

## 12. Limitations & Uncertainties

- **No positive class.** Recall and any "success detection" claim are
  NOT_ESTIMABLE. The constructed seated states are not physical positives.
- **No independent ground truth.** The 2026-12-06 labels use B's side
  measurement; the 2026-12-01 labels use the operator's after-run visual; the
  2026-12-04 label is a researcher confirmation without a side post.
- **Retrospective split.** The 2026-12-06 holdout is later in time but was not
  blind; the rule family was chosen after the inventory. The thresholds are
  existing code values, not tuned on the holdout, but the choice of C is still
  post hoc.
- **No captured timestamps.** The 2026-12-06 timestamps are file/session
  derived; the 2026-12-01 after-release crops have no release-to-capture time.
- **No short-window hardware measurement.** The 6.6 s p50 is the post-retreat
  measurement, not C's 2 s design window.
- **Single cell/object/operator.** No generalisation claim.
- **EvoVLA was not reproduced.** The paper's claims are the authors'; only the
  abstract and README were read.
- **The constructed/simulated cases are not physical.** The DTC files are
  domain 43 and the synthetic sequences are state-logic tests.

## 13. References

Primary source:

- EvoVLA, *EvoVLA: Self-Evolving Vision-Language-Action Model*, arXiv:2511.16166,
  submitted 2025-11-20, Zeting Liu, Zida Yang, Zeyu Zhang, Hao Tang.
  <https://arxiv.org/abs/2511.16166>, accessed 2026-12-07 (abstract only).
- `AIGeeksGroup/EvoVLA`, <https://github.com/AIGeeksGroup/EvoVLA>, MIT
  license, README and release notes, accessed 2026-12-07. Training/evaluation
  code and external pre-trained weights; not run. Source record:
  [`references/manipulation/20261207-evovla-stage-hallucination.md`](../references/manipulation/20261207-evovla-stage-hallucination.md).

Ecosystem evidence:

- `research_audit/G0-R1/01_ATTEMPT_REGISTER.jsonl` `sha256:dcbb7209…`;
  `03_GROUND_TRUTH_AUDIT.md` `sha256:c0f33576…`;
  `05_DATASET_FEASIBILITY.md` `sha256:32d7b3e1…`.
- `research_audit/G1-FEAS/05_BASELINE_DESIGN.md`,
  `06_EXPERIMENTAL_FEASIBILITY.md`; `MVE-0B/05_IDENTIFIABILITY_ASSESSMENT.md`,
  `06_MINIMUM_OBSERVATION_REQUIREMENTS.md`.
- `jcheng-skills` `1875c73`: `skills/verification/verify_insertion.yaml`
  `sha256:14b27ac8…`; `src/jcheng_skills/traditional.py`
  `sha256:4a35e653…`; `replay/records/rec.insertion.side-*.yaml`.
- `jcheng-benchmark` `592a00a`:
  `benchmarks/suites/skill-replay-agreement-v1.yaml`;
  `evidence/benchmark_20261206_skill_replay/`.
- `jcheng-system` `a2282f4`:
  `deploy/piper-cell/evidence/20261201_pick_place/`,
  `20261201_tray_retry_pick_place/`; `docs/PIPER-MAINLINE-STATUS.md`.
- `jcheng-perception` `cc67941` (and the `labelme-tray-pose-20261205`
  worktree): `docs/LABELME_TRAY_POSE.md`; `servo_session/side_slot_check.py`,
  `side_depth.py`.
- DTC 2026-12-07: `.worktrees/dtc-calibration/evidence/20261207_dtc/`
  `slot_drop_center.json`, `slot_drop_offset2mm.json`, `demo_chain.json`.

The full SHA-256 list is in
`experiments/20261207-evovla-stage-evidence/data/sources.json`.

---

Evidence grades: **S** reproduced on this system · **A** direct primary source
or code · **B** credible indirect evidence · **C** inference from existing
evidence · **D** unverified hypothesis.
