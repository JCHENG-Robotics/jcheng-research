# Historical experience mining and integration — JCR-MMR-002 dual-arm corpus

> Status: **draft; self-review only**. Reproducibility: run `HXM-20261202`
> (mining) and `HXI-20261203` (integration), local/offline only. No real robot,
> no external upload. The corpus is owner-authorized with no redistribution.

## 1. Question

Can a 2026-08/09 legacy dual-arm teleop corpus become a reusable experience asset
for a heterogeneous robot ecosystem (JCR-MMR-002/AR5, PiPER X, future devices), rather
than a one-off dataset?

## 2. Prior state

The corpus was imported as `jcr-mmr-002` (`jcr-mmr-002` alias) into a ROS-free
native store. Its scale was reported as 978 episodes / 565,253 frames, but the
visual assets, truth semantics, motion structure, runtime compatibility and
device-transfer potential had not been independently evaluated.

## 3. Sources and evidence grades

| source | grade | use |
|---|---|---|
| raw LeRobot v3 exports (8 datasets, 3 cameras) | A (local files, hash-pinned) | all counts, video, actions |
| native `jcheng.dataset.v1` store | A (manifest + SHA256SUMS) | canonical action/state cache |
| teleop `state` channel | C (command cache, `commanded`) | motion statistics only |
| JCR-MMR-002 joint limits profile | C (site limits union observed envelope) | envelope checks |
| AR5L/AR5R URDFs | B (official vendor model, unverified unit) | model FK |
| PiPER X URDF/profile | B (simulation model/vendor data) | model IK |
| task labels | C (object descriptions, no outcome) | context only |

The `commanded` channel is not a measurement. No physical accuracy, dynamics or
task-success claim is made anywhere in this report.

## 4. Method

- Independent recount from raw parquet, one startup frame dropped per episode.
- Header and first-frame decode of all 155 video files; compare with episode
  metadata.
- Episode-level motion statistics and deterministic segmentation; candidate
  primitives with 10-seed KMeans stability and split-half ARI.
- Cross-session action models: train 0813/0814/0815/0817, validate 0818, test
  0826; residual TCN/MLP at h8/h16/h32 with three seeds.
- Visual policy: ACT on 0826-200 ep 0–179, test 180–199, cross-session 0902;
  state-only and action-history controls.
- Runtime: MockStack replay of historical trajectories; five stress findings.
- Cross-embodiment: AR5 model FK, position-only and SE(3) IK with a
  calibration/held-out episode split.

## 5. Findings

1. **The corpus verifies exactly:** 8 datasets, 978 episodes, 565,253 frames,
   6.28 h, 16-D actions; 155/155 videos decode, 19.25 h, 30 GB.
2. **It is single-grasp, dual-motion:** 130 left-gripper episodes, 848 right,
   **0 dual-grasp**. Early sessions alternate arms; 0818+ is right-only.
3. **Visual assets were already present** in the raw LeRobot v3 exports; all
   eight load with three camera features. PNG materialisation is unnecessary.
4. **Primitive grammar:** 10,527 segments → 24 candidate primitives (ARI mean
   0.87, min 0.81); right grasp-like → transport 0.65; left release → right
   free-space 0.51. Vocabulary drifts by session.
5. **Persistence dominates action prediction:** constant velocity beats every
   neural model at h8 (CV 0.01774 vs residual TCN 0.02054); the neural-superiority
   hypothesis is rejected at this data scale.
6. **Runtime compatibility:** raw 25 Hz steps exceed the 0.08 rad rule (7/8
   probed episodes); the arbiter defaults to 20 commands/s; a rate-limited frame
   was soft and could still end in COMPLETED (fixed in system PR #139).
7. **Cross-embodiment:** position-only retarget is sub-mm after a base-yaw
   hypothesis, but SE(3) pose retarget has **13.3° median orientation error** and
   0.8% pose success. Position-only success is not pose transfer.

## 6. Negative results

- No neural action model beats constant velocity at h8/h16/h32 on the
  cross-session split.
- Position-only sub-millimetre tracking does not survive orientation evaluation.
- A 2500-step ACT baseline is underfit and does not beat state-copy/ZOH/CV; no
  visual-contribution conclusion is supported.
- Raw 25 Hz teleop cannot be replayed directly under the 0.08 rad stream rule.

## 7. Hypotheses for the next round

- H1: a residual target plus a stronger sequence representation can beat CV at
  h8 without closed-loop data.
- H2: a converged ACT on 180 episodes will beat state-only/action-history
  controls on held-out episodes.
- H3: a measured AR5 sign/zero/tool frame will reduce SE(3) orientation error
  below 5° on held-out episodes.
- H4: session-cohort primitive vocabularies are more stable than one global
  vocabulary.

## 8. Minimum viable experiments

| MVE | status |
|---|---|
| corpus recount + all-video probe | done |
| 10-seed primitive stability | done |
| residual action models h8/16/32 × 3 seeds | done |
| ACT full-session + no-vision controls | in progress / next |
| runtime F5 reproduction + fix | done (PR #139) |
| position-only vs SE(3) IK | done |
| measured AR5 signs/zeros/cell frame | blocked (no unit session) |

## 9. Decision

| asset | decision |
|---|---|
| corpus inventory, truth rules, visual loading | **ADOPT** into Learning evidence |
| reusable experience pipeline | **ADOPT** (PR under review) |
| primitive library | **INCUBATE** (candidate-only) |
| residual action models | **INCUBATE** (negative vs CV) |
| ACT visual policy | **INCUBATE** (underfit) |
| SE(3)/absolute retarget | **DEFER** (orientation/calibration) |
| collision evaluation | **BLOCKED** (no verified checker) |
| neural superiority over CV | **REJECT** at this scale |
| raw 25 Hz direct replay | **REJECT** |

## 10. Limitations

- `state` is a command cache; no measured-joint or dynamics claim.
- No task-success labels; closed-loop policy evaluation is not available.
- The JCR-MMR-002 unit, signs, zero offsets and cell frame are unverified.
- The 180°/90° base transform is fitted on one episode, not calibrated.
- Runtime reproduction is on the ROS-free mock, not the C++ executor.

## 11. Reproduction pointers

- Mining run: `runs/historical-experience-mining/HXM-20261202/` (learning
  branch `research/historical-experience-mining-20261202`, commit `6d8551a`).
- Integration run: `runs/historical-experience-integration/HXI-20261203/`
  (branch `research/historical-experience-integration-20261203`).
- Review: `HXM_EVIDENCE_REVIEW.md`; Ops: `jcheng-ops` PR #28; system fix:
  `jcheng-system` PR #139.

## 12. Open questions

1. Can a learned model beat CV with a residual/SE(3)-aware representation?
2. Does visual input help once ACT converges, or does the command cache dominate?
3. What measured frame/sign/zero calibration is required before any transfer?
4. Which primitives are stable across sessions and devices?

## 13. References

- HXM-20261202 reports in `jcheng-learning` (DATASET_AUDIT, MOTION_INTELLIGENCE,
  MOTION_PRIMITIVE_DISCOVERY, ACTION_LEARNING, VISUAL_DATASET_RECOVERY,
  RUNTIME_STRESS, CROSS_EMBODIMENT).
- HXI-20261203 INTEGRATION_REPORT and HXM_EVIDENCE_REVIEW.
- ROKAE AR5L/AR5R URDF (official vendor model, unverified unit).
- AgileX PiPER X URDF/profile (simulation/vendor data).
