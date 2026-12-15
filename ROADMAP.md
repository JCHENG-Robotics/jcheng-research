# ROADMAP

> Status: v0.1.0, last updated 2026-12-06; 2026-12-11 batch added. English canonical.

## 2026-12-11 batch (drafts)

- DTC-CRM contact envelope ([#53](https://github.com/JCHENG-Robotics/jcheng-research/pull/53)):
  offline MuJoCo; H1/H2 supported, H3/H4 falsified, insertion a wedge failure.
  Single engine, approximated pad geometry, Gazebo divergence unresolved.
- PiPER X kinematic identity ([#54](https://github.com/JCHENG-Robotics/jcheng-research/pull/54)):
  K1 reconstruction passes. K2 independent historical pose verification is
  blocked by missing independent observations and unverified camera extrinsics
  and time sync. K3 command replay verification is blocked by unconfirmed control
  mode, action timing and session initial state. Evidence is pinned to unmerged
  feature branches.
- OCM Generation-1 ([#58](https://github.com/JCHENG-Robotics/jcheng-research/pull/58)):
  L2 simulation, B3 0.677 mm vs B0 4.425 mm median final tray error, all 12
  Benchmark v2 decisions fail, C5 rejected. Draft, in review.

No report is reviewed; the next step is review, not promotion.

## Retention and tray precollection (2026-12-08, synced 2026-12-10)

Offline read-only audits of existing records; no robot, camera, DDS or motion.

- PiPER retention MVE: 57 recorded grasps, 52 replay-eligible, 0 independently
  labelled, 56 unresolvable; the 51/51 DTC observation replay is not a retention
  replay and the 10+10 gate fails. No `result.md`; B remains the offline
  baseline and the next step is collection plus independent labelling.
- Label gate v2 fixes the acceptance rules (duplicate trials counted once,
  dev/val-only feasibility, ≥30 distinct paired frames with p95 ≤33.3 ms and
  max ≤50 ms camera-bus sync, lift + 1.0 s primary metric, separate place
  outcome). The P01 packet is prepared but uncaptured; P01 stays uncounted.
- Tray acceptance round 3: 0 formal `blind_real` trials, performance
  `not_evaluable`, readiness 0/0/0 `not_met`; regression 2/2 true negatives.
- MVE-2 precollection: 3/3 constructed cases and 19/19 mixed-denominator
  fixture pass; nine MVE-1 artifacts byte-identical to `b4fcb43`.

Confirm reference labels and acquisition evidence before treating the
precollection workflow as formal acceptance. No review has been recorded.

## Offline experiment results (2026-12-07)

The [HexaShell mock baseline](experiments/20261207-hexashell-transfer/result.md) accepted 40/40 nominal cases over four device/layout groups. The [EvoVLA-inspired gate](reports/20261207-evovla-stage-evidence.md) is formally inconclusive; the [tray acceptance workflow](experiments/20261207-piper-tray-acceptance/result.md) has zero formally scoreable blind trials. Transfer evidence covers task semantics. Formal tray evaluation requires independently labelled samples (20/20/10 eligible trials).

## Current state

| Item | State | Evidence |
|---|---|---|
| Repository skeleton, protocol, report template, gate | Complete | `scripts/check_repo_gate.sh`; CI `research-gate` |
| Investigation reports | 28 reports: 26 drafts, 2 self-reviewed only; independent reviewer pending (2026-11-25 to 2026-12-08) | [reports index](reports/README.md) |
| Experiment records | 29 records: 18 with `result.md`, 11 design-only or replay/evidence directories (2026-12-11) | `experiments/`; [reports index](reports/README.md) |
| Recent investigation batch | Drafts: nanoAstra VLM assessment, JCR-MMR-002 historical experience mining/integration, analysis-scene replay reference, Xiaomi-Robotics-U1, JCR-MMR-002-AGX instruction-grasp absorption, ERCS JCR-MMR-002 event stream, 5090 π₀.₅/RL-token + AGX Thor records (2026-11-30 to 2026-12-04); earlier Manifold AI WorldScape, time quality / clock domains, Contact Harness, Mibot-RUA / RoboDojo, Eden, RoboUniverse-10K, SmolVLA TensorRT | [reports](reports/README.md) |
| Any accepted research conclusion | None; no independent review has signed off | `ACCEPTANCE.md` |

## Milestones

| Milestone | Scope | State | Exit criterion | Evidence |
|---|---|---|---|---|
| R0 | Protocol, report template, output contract, repository gate | Complete (2026-11-25) | Gate passes locally and in CI | `ACCEPTANCE.md` |
| R1 | First investigation report | In progress: 28 reports, none independently reviewed | `reports/` contains a 13-section report whose key conclusions carry S–D grades, whose sources are recorded in `references/`, and which ends in a decision or a minimum viable experiment. This is met in form by several drafts; review and sign-off are outstanding | [reports/index](reports/README.md) |
| R2 | First minimum viable experiment | In progress: 12 run records, 11 design-only or replay/evidence directories | `experiments/<id>/` contains design, data, logs and result, with the rollback statement and the actual run date | [SmolVLA TRT result](experiments/20261129-smolvla-trt/result.md); [AGX Orin probe result](experiments/20261126-agx-orin-stack-probe/result.md); [analysis replay](experiments/20261203-piper-v11-replay/repro_analysis_variant.md) |

## Next

1. **Review the draft backlog.** Twenty reports are drafts with the reviewer
   pending. Prioritise the newest batch (nanoAstra, JCR-MMR-002 historical experience,
   the analysis-scene replay, Contact Harness, Mibot-RUA / RoboDojo, Eden,
   RoboUniverse-10K, SmolVLA TensorRT) and record an explicit
   adopt/borrow/defer/reject decision. A draft is never cited as accepted.
2. **Run the design-only experiments where a host exists.** VP-VLA ArmPi,
   RLinf PICO→Piper X, SAM3 6 GB, Ultralytics runtime audit and nanoAstra
   primitive audit are pre-registered but not run (the nanoAstra MVE-1 needs a
   9B serving host). Hardware execution still needs the separate per-session
   operator authorization defined in the ecosystem root `AGENTS.md`.
3. **Keep compute-host measurements separate from robot validation.** The AGX
   Orin and laptop runs (SmolVLA TensorRT, advisory service, SAM3/Qwen) are
   compute-host measurements; they carry no robot-motion or task-success claim.
4. **Open follow-ups from reviews**, not yet prioritised:
   - the constant 10–14 mm cross-view offset in the perception fixed-point run
     (external extrinsic suspect);
   - LiDAR mount pose and `/scan` quality before any mobile navigation;
   - the unverified S7 stale-state injection and S9 runtime publisher detection;
   - replay-vs-hardware gap for MoveIt plan-only and the full G8 sequence.

## Out of scope

- Runtime, driver, launch or configuration code that the robot could load.
- ROS, DDS, device or bus access of any kind.
- Accepting a claim on behalf of a product repository; `ACCEPTANCE.md` here
  covers this repository only.
- Publishing private plan material or third-party confidential material.

## Dependencies

- No runtime dependency in either direction.
- Reports may cite the current `jcheng-interfaces` contract (v0.4.0 as of
  2026-11-30); citing a contract does not create a dependency.
- Hardware experiments inherit the authorization and safety rules of the
  ecosystem root `AGENTS.md` and the owning repository.
