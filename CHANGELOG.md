# Changelog

All notable changes to this repository are documented here.

The format is [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- **2026-12-11 — offline and simulation draft batch.** Added the DTC-CRM
  contact-envelope experiment (H1/H2 supported, H3/H4 falsified; single engine),
  the PiPER X kinematic-identity diagnostics (K1 passes; K2 independent historical
  pose verification blocked by missing independent observations and unverified
  camera extrinsics and time sync; K3 command replay verification blocked by
  unconfirmed control mode, action timing and session initial state; evidence on
  unmerged branches), the OCM Generation-1 L2
  simulation report (B3 0.677 mm vs B0 4.425 mm; all 12 Benchmark v2 decisions
  fail; C5 rejected) and the G1.1/G2R and G1.2 lineage/bimanual records.
  Counts rise to 28 reports (26 drafts, 2 self-reviewed only) and 29 experiment
  records (18 with `result.md`). Nothing is reviewed or promoted; no hardware,
  calibration or deployment claim is added.

- **2026-12-10 (sync).** Documentation sync through 2026-12-10 for the 13
  commits after the 2026-12-06 sync, with the counts and gate outcomes the
  records actually contain. Nothing is reviewed or promoted.

  - PiPER retention MVE audit (read-only, offline): 57 recorded grasps, 52
    replay-eligible, 4 static-image only, 1 excluded, **0 independently
    labelled**, 56 unresolvable; the 51/51 DTC observation replay is not a
    retention replay and the 10+10 data gate fails. No `result.md`, no C
    generation; B stays the offline baseline.
  - Label gate v2 and the P01 first-positive packet: duplicate trials count
    once, feasibility is dev/val-only, camera-bus sync needs ≥30 distinct paired
    frames (p95 ≤33.3 ms, max ≤50 ms), the primary metric is lift + 1.0 s with
    place outcome separate. P01 was not captured (no session authorization); the
    only dry run was synthetic and P01 stays uncounted.
  - Tray acceptance round 3: 0 formal `blind_real` trials, performance
    `not_evaluable`, readiness 0/0/0 `not_met`; regression P03/P04 2/2 true
    negatives; 7 partition-scoring tests pass.
  - MVE-2 precollection importer: 3/3 constructed cases and 19/19
    mixed-denominator fixture pass; nine MVE-1 artifacts byte-identical to
    `b4fcb43`.
  - Report and experiment counts refreshed to 27 reports (25 drafts, 2
    self-reviewed only) and 23 experiment records (12 with `result.md`). The new
    PixelCodePolicy draft is added to the recent-draft list.

- **2026-12-08.** The [retention preregistration](https://github.com/JCHENG-Robotics/jcheng-research/pull/49) and [MVE2 precollection](https://github.com/JCHENG-Robotics/jcheng-research/pull/52) record trial definitions and precollection checks. The formal tray evidence still lacks independently labelled, scoreable blind trials.

- The [HexaShell mock baseline](experiments/20261207-hexashell-transfer/result.md) accepted 40/40 nominal cases over four device/layout groups. The [EvoVLA-inspired gate](reports/20261207-evovla-stage-evidence.md) is formally inconclusive; the [tray acceptance workflow](experiments/20261207-piper-tray-acceptance/result.md) has zero formally scoreable blind trials.

- OCU Closure L2/L3 (2026-12-06): exploratory engineering-verification protocol,
  results, claim-evidence matrix and threats to validity for one Gazebo physics
  sub-task and one real-data replay episode. The OCU-B01 negative result is
  preserved unchanged.

### Added

- P01 sync sample counting (2026-12-08): count distinct original camera
  frames; repeated rows for the same `camera_ns` count once, while different
  camera frames may share one bus sample when the bus rate is lower. The
  regression covers 30 repeats of one pair (`samples=1`, rejected) and 30
  distinct frames (accepted under the existing p95/max gate). No capture or
  labelling was performed; P01 remains uncounted.
- Pixel Code Policy P01 offline packet (2026-12-07): a collection/sync/labelling/
  acceptance runbook, a camera-bus sync statistics tool (>=30 paired samples,
  p95 <=33.3 ms, max <=50 ms; a 10 s offset fails), a v2 single-trial manifest
  template and a two-labeler sheet. No session authorization was available, so
  no capture, labelling or real acceptance was performed and P01 is not counted.
  A synthetic dry run verified `--check-files --details` with `gate=None`.
- Pixel Code Policy v2 label acceptance (2026-12-07): feasibility counts only
  dev/val and confirmation only holdout; duplicate physical trials (same video
  hash and overlapping `[close-0.5, decision]`) count once; camera-bus sync
  requires >=30 paired samples with p95 <=33.3 ms and max <=50 ms
  (missing/out-of-tolerance excluded before the denominator); the primary
  metric is fixed at `lift+1.0 s`, with post-decision slip and place outcome
  recorded separately; a closed-but-not-lifted trial is an observability
  sample, not a retention negative. The v1 design, audit and plan snapshots
  are preserved.
- Restored the Pixel Code Policy source set from the owner attachment: the
  original design (canonical; 5 Hz p95 ≤100 ms / p99 ≤200 ms and the
  zero-false-confirmation rules), the upstream three-bundle synthetic smoke log
  (interface evidence only), the draft report and the source registry. Added
  `design_alignment.md` (the reconstructed design is superseded), a label
  manifest schema and validator with offline self-tests, and the frozen batch-1
  10+10 collection/review plan. PiPER retention stays Inconclusive; B's real
  replay is not started. No robot, DDS, camera, device or runtime repository
  was touched.
- Pre-registered MVE `experiments/20261207-pixel-code-policy/`: whether a
  PiPER X object is still held after lift, compared as A (gripper close travel,
  diagnostic), B (the `jcheng-perception` retention observer) and C (one
  demo-generated offline visual observer). The read-only audit counts 57
  recorded PiPER grasps, 52 replay-eligible (continuous frames) and **0
  independently labelled**; all 56 PiPER trials are `unresolvable`, the 51/51
  DTC observation replay is not a retention replay, and the data gate
  (10 positive + 10 negative) fails. The real paired replay, C generation and
  `result.md` were not run; the decision is to collect and independently label
  data. Offline only: no robot, DDS, camera, device or runtime repository was
  touched. At that commit the referenced report and upstream smoke log were
  supplied outside this repository; they were restored on 2026-12-07.
- Draft report `reports/20261207-evovla-stage-evidence.md`, source record
  `references/manipulation/20261207-evovla-stage-hallucination.md` and
  experiment `experiments/20261207-evovla-stage-evidence/`: a pre-registered
  historical replay of the PiPER X tray place, testing whether a deterministic
  short-window/object–target gate reduces the "command COMPLETED, tray not
  seated" false advance. The frozen set has 0 positives, 5 negatives and 0
  independent labels, so the formal result is `inconclusive`; the exploratory
  A/B/C replay reports 5/5, 2/5 and 0/5 false advances. No robot, DDS, device or
  motion was used.
- Follow-up `experiments/20261207-evovla-stage-evidence/result_followup.md`:
  split B / B+spatial / B+spatial+temporal on the same six historical
  episodes. Spatial evidence alone reproduces every original C verdict
  (4/6 changed by spatial, 0/6 by temporal); the three invalid-input paths
  (missing `dy`, NaN `dy`, negative window) now return `unknown`. The original
  result and frozen manifests are unchanged; v1 is reproduced from
  `tools/replay_v1_snapshot.py`.
- MVE-2 offline import/validation entry
  `experiments/20261207-evovla-stage-evidence/tools/mve2_run.py`: converts the
  collection record contract to the replay format, preserves IDs, physical
  labels, independence and invalid reasons, and computes the frame span and
  release-to-frame times separately. Three constructed cases pass: stable
  seated (B/S/T success), missing release (temporal `unknown`), rebound
  (spatial success, temporal failure). No hardware.
- MVE-2 pre-collection hardening
  `experiments/20261207-evovla-stage-evidence/result_mve2_precollection.md`:
  capture time-source and traceable clock-domain conversion checks, side-depth
  calibration, per-frame depth sequence validation, duplicate `episode_id`
  detection with retained conflicts, and a formal/constructed/fixture
  denominator split. Three constructed cases pass 3/3, the mixed denominator
  fixture 19/19, and the nine MVE-1 artifacts remain byte-identical to
  `b4fcb43`. No hardware.
- Draft report `reports/20261206-skill-contract-generation1.md`, source record
  `references/datasets-benchmarks/jcheng-skills-generation1.md` and the
  pre-registered MVE-0 `experiments/20261206-skill-false-success/design.md`:
  whether the Generation-1 skill contract, traditional offline providers and
  replay corpus are a sound basis for offline provider development and a
  hardware-validation plan. The record is graded, and no hardware was used.
- OCU Generation-1 evidence (2026-12-06): the offline capability report, the
  pre-registered OCU-B01 retrieval experiment design and result (H1 not
  supported; ZOH beats cross-episode retrieval), the claim-evidence matrix, the
  offline capability matrix and baseline SHAs, the real-robot validation plan
  (not executed) and the reproducibility guide. All work is offline; no robot,
  DDS domain, device or Skills repository was touched.
- Draft report `reports/20261130-nanoastra-vlm-manipulation.md`, source record
  `references/manipulation/nanoastra.md` and primitive-audit design
  `experiments/20261130-nanoastra-primitive-audit/design.md`: a semantic-action
  VLM release assessment. The 17.8% headline is the paused protocol and
  simulation-only; closed-loop 11.2%/12.9% use a simulated H20 latency model.
  Recommendation is borrow/reject for the PiPER cell, with no real-robot run;
  MVE-1 (prompt-only 9B probe) is blocked on a serving host.
- Draft report `reports/20261203-hxm-historical-experience.md`: mining and
  integration of the historical JCR-MMR-002 dual-arm corpus — data truth, primitive
  grammar, action/visual learning, runtime compatibility and cross-embodiment
  limits. Recorded result: classical CV beats the neural baseline at h8, ACT
  underfits, and SE(3) orientation fails; HXM-20261202/HXI-20261203 live in
  `jcheng-learning`. Draft; self-review only.
- Reproducible analysis-scene replay reference
  (`experiments/20261203-piper-v11-replay/repro_analysis_variant.md`;
  `references/manipulation/piper-v11-replay.md`): `jcheng-simulation` PR #13
  rebuilds the analysis scene with `--scene-variant analysis`. The 2026-12-04
  full run is 64/101 picked, 68/101 placed, 0 errors, per-episode identical to
  the 2026-12-03 run. The checked-in default scene differs (124x82x45 mm box,
  25 mm pads), and the 44 mm analysis box is not the measured 42.93 mm.

- Source record `references/manipulation/piper-x-sim-sync-v11.md`: the 5090
  working tree's Piper X geometric sync (v1.1 printed fingers, rubber pad, two flat
  contact boxes per finger, wrist cameras moved 27.0 mm / rotated ~15°, black tray),
  read from the `sim_sync_09` audit. It fixes the attribution that file mtimes alone
  left open and records the unresolved part: the real 1124-100 corpus shows a
  57.0 mm median grasp opening while the new simulation puts the pads 81.26 mm
  apart, and no 1124-100 episode is picked up in replay (0/101 versus 42/50 on the
  old data and scene). Also states the two geometry groups that must not be mixed
  in training or A/B comparison.

### Changed

- Provenance wording in the 5090/3090 records: the working trees are the owner's
  own work, not a colleague's, so the records no longer frame them as third-party
  material (no licence question, and the open questions are answerable directly).

- Draft report `reports/20261203-ercs-jcr-mmr-002-event-stream.md` and source record
  `references/system/ercs-jcr-mmr-002-event-stream.md` (3090 colleague tree: JCR-MMR-002 control
  service owns lease/safety/admission/execution/Episode truth; Dataset-ON/OFF
  share one canonical event semantics; event read+ACK bound to episode identity
  and consumer token; an unacked episode blocks the next; buffer-full fails
  closed; native contract 7 / wire 31 / ROS2 contract 9; self-reported state is
  PREQUAL/TARGET_REQUIRED with hardware, cameras and cross-machine unverified,
  and the producer has no persistent spool). Recommends absorbing four recording
  semantics into jcheng-learning and no code; the MVE in §11 is designed, not run.

- Two absorbed source records from the 5090 colleague tree (read-only audit,
  nothing executed): `references/manipulation/piper-x-rlt.md` (π₀.₅ + RL-token
  stage 1; the vision-tower key mismatch that silently left the policy blind,
  the teacher-forcing shortcut that let the decoder bypass the bottleneck, the
  per-sample `prev_dropout` deviation, v1–v6 author-reported metrics, the
  left/right label inversion, and the frozen 5-item stage-1 → stage-2 contract)
  and `references/system/piper-x-thor-deploy.md` (Jetson Thor FP16 π₀.₅/FlashRT
  notes: the `_enc_x` prefix probe at 0.042 ms, the fixed-mode 828-valid-rows vs
  padded-968-rows mask trap, and the line-verified dual-PiPER 14-key driver
  interface). Extends `references/manipulation/piper-x-assets.md` §4.4 with the
  locally modified gripper finger meshes (104 KB → 328 KB, `.stock` originals
  byte-identical to upstream, an unreferenced `gripper_pad_v11.stl`) and the
  resulting data-provenance risk. All author metrics are graded B (recorded,
  not reproduced); no weights, caches or vendor assets were copied.

- Draft investigation report
  `reports/20261202-time-quality-and-clock-domains.md` (R5): the ecosystem has
  capture and receipt stamps but no propagated timestamp quality/uncertainty,
  and `RobotState` has no observation mask. Recommendation: keep a local clock
  registry/quality enum in `jcheng-perception` (MVE-0 run, 17 tests), propose
  C3/C4 without changing `jcheng-interfaces`, and make no PTP/sub-millisecond
  claim. Source record:
  `references/perception/time-synchronization.md` (ROS 2 clock design,
  `message_filters` ApproximateTime, RFC 5905, `clock_gettime(2)`, IEEE 1588
  landing page); cross-host drift experiments are designed, not run.
- Draft investigation report
  `reports/20261130-manifold-ai-worldscape-policy.md` (Manifold AI / 流形空间,
  WorldScape and WorldScape Policy): an open-weight world-action model and an
  event-grounded data pipeline; the assessment keeps it as a design reference
  and pre-registers MVE-0 (event labels), MVE-1 (checkpoint load + 7-D adapter)
  and MVE-2 (small fine-tune vs BC), none run. No runtime, training or hardware
  dependency; the report remains a draft with the reviewer pending.
- Draft investigation report
  `reports/20261128-robouniverse-10k-agent-benchmark.md` (RoboUniverse-10K,
  arXiv:2611.31002v1): an evaluation corpus and Harbor/Docker harness for LLM
  coding agents in Isaac Sim, with 10,807 environments (4,132 Franka, 6,675
  AgileX Piper dual-arm) and a 500-task zero-shot benchmark, not a robotics
  framework. Recommendation: no runtime or training dependency; keep as a
  design reference and one asset pointer under license review. The 18–44 GiB
  per-simulation requirement and 67 GB model server are far above this host;
  the Real2Sim builder is unreleased and the dataset card has no license field.
  Adds `references/datasets-benchmarks/robouniverse-10k.md`; MVE-0 is partial
  (one Franka package audited), MVE-1/2 are not run.
- Draft investigation report
  `reports/20261127-mibot-rua-robodojo-agent-track.md` (RoboDojo agent track):
  the 83.94 / 79.33% `Avg. (w/o Open)` entry is a rule-flagged, single-seed
  agent-track data point, not Xiaomi's VLA; its public adapter drives an ARX X5
  through GPT-6-Astra, and the task-routed RSI priors are documented. Adds
  `references/datasets-benchmarks/robodojo-mibot-rua.md`; MVE-0 (metric
  recomputation) and MVE-1 (task-routing/priors audit) pass, MVE-2/3 are not
  run.
- Draft investigation report
  `reports/20261128-eden-genesis-robot-learning-framework.md` (Eden,
  `embodied-ai-nexus/Eden` v0.1.1, Apache-2.0): a substantial GPU-RL framework
  built on Genesis, but an application-layer project, not a Genesis-org release.
  It has no ROS 2 package, no Piper/ArmPi asset and a vendor-SDK deployment
  path, so the recommendation is design reference only, not a dependency. Adds
  `references/datasets-benchmarks/eden-framework.md`; the Piper 6 GB MVE-0 is
  designed, not run.
- Draft investigation report
  `reports/20261129-smolvla-trt-fp16-attention.md` (SmolVLA `lerobot/smolvla_base`
  on an AGX Orin, TensorRT 11.4.1): moving the attention/RoPE fp32 upcast to
  fp16 (lerobot's custom `eager_attention_forward`, `apply_rope`, and the vision
  SDPA math fallback) takes the 10-step engine from 105.5 to **99.41 ms**
  (10.06 Hz), with `max_abs` 0.0061/0.0028 vs same-graph eager and 0.0106 vs
  production bf16 on the true bf16 fixture; the 5-step engine is 82.93 ms
  (12.06 Hz) but moves actions by 0.12–0.14 max / ~9e-3 mean (10–20× the fp16
  error), so it is built but not the default; whole-graph CUDA graph 99.42 vs
  99.41 ms without, so splitting prefix/step engines is rejected. Adds the
  experiment record (`experiments/20261129-smolvla-trt/`, scripts/data/logs) and
  the source record `references/manipulation/smolvla-tensorrt.md`.
- Draft investigation report
  `reports/20261128-contact-harness.md` (Contact Harness, arXiv:2611.29377 v1,
  and `NTUMARS/Contact-Harness` at `5827438`: frozen-VLM agent + textual skills +
  force-aware motion clipping; 136/150 real connector insertions and 96.7%
  simulated success are self-reported, the Rokae control stack and
  15-connector prompt are not released, and the released real-robot path is
  Franka on ROS 1 Noetic with force only; the method is training-free but
  prompt-engineered, the soft limit is a bound not a force cap, and the
  closed-model/token/latency costs are material; JCHENG fit is limited by the
  5-DoF arm, the missing F/T and compliant control, and the `ExecuteMotion`
  motion-authority boundary). Adds the source record
  `references/manipulation/contact-harness.md` and the MVE-0 (Contact-4
  simulation smoke test on the RTX 3060) / MVE-1 (harness-to-gateway mapping)
  designs in §11; both are designed, not run.
- Measured two-camera capacity with the real `AdvisorDetector`: front +
  wrist each offered 1 Hz for 60 s, queue depth 2. Only **36/120 (30%)**
  were processed and 84 dropped; total throughput **0.519 req/s**; per-camera
  p50 **4.44 s** / p95 4.50 s, 0 errors. One Orin service cannot sustain two
  cameras at 1–2 Hz; production should plan ≤0.2–0.3 Hz per camera (or one
  camera), or add a second service/GPU. Data
  `experiments/20261126-agx-orin-stack-probe/data/ds_capacity_2cam.json`.
- Ran a 500-unique-frame advisory-service test from the laptop over Wi-Fi
  (250 front + 250 wrist; 1003 ep≥120, 1014, 1015): 0 errors, 412 judge /
  7 skip / 81 no-mask, p50 2.15 s / p95 3.74 s / max 4.03 s — essentially
  identical to the loopback run (2.11/3.77/4.02), so the Wi-Fi hop adds
  ≤0.04 s; service RSS 1,387→2,086 MB then plateau, Qwen plateau; G4
  p95 <1.5 s still not met. Data
  `experiments/20261126-agx-orin-stack-probe/data/ds_uniq500_*`.
- Added Appendix A to `reports/20261126-ultralytics-repository-review.md`:
  license-clean detector alternatives (D-FINE-N, RTMDet-tiny, LW-DETR-T,
  RF-DETR-N/S, PicoDet/NanoDet) with same-harness COCO/T4 numbers, integration
  and training caveats, and a recommendation. No new experiment was registered.
- Recorded the first perception-side advisory client: `jcheng-perception`
  branch `feat/advisor-client-20261126` (`d0563e1`) adds the `sam3_advisor`
  backend (only JUDGE -> box, SKIP/NO_MASK empty, errors fail closed), 107
  tests, repository gate ok, and a two-frame live HTTP smoke (0.961/3.39 s,
  0.973/2.24 s). Not merged and not deployed; the report §9.5 now says so.
- Draft investigation report
  `reports/20261126-ultralytics-repository-review.md` (Ultralytics at
  `v8.4.219` / `3a31e32`: 233 files / 83.6k LOC, 230 tests, AGPL-3.0 +
  Enterprise dual licensing, the vendor's public position that even private
  internal use requires publishing the whole app, default Google Analytics /
  Sentry / auto-install / `weights_only=False`, YOLO26 paper and Pi 5/Orin
  numbers, YOLO27 unreleased, and the fit with the existing five-backend
  perception stack). Adds the source record
  `references/perception/ultralytics-repository.md` and the pre-registered
  `experiments/20261126-ultralytics-runtime-audit/design.md` (MVE-1…3; not run).
- Draft investigation report
  `reports/20261126-rlinf-piper-pico-data-collection.md` (RLinf at
  `ed0e1b83`: the PICO VR chain is implemented, but `PiperEnv` rejects every
  teleop device (`TELEOP = ()`) and lacks the kinematics that `PicoJoint`
  requires; the vendor `pyAgxArm` layer does support `piper_x`, `move_p()` and
  TCP/flange conversion, so the route is a CARTESIAN_POSE environment rather
  than hand-written IK; includes community implementations and their licences).
  Adds the source record `references/manipulation/rlinf-piper-pico.md` and the
  pre-registered `experiments/20261126-rlinf-piper-pico-mve/design.md` (MVE-0…3;
  not run).
- Ran a 500-request advisory-service test on the Orin (200-frame pool
  cycled 2.5×): 0 errors, 427 judge / 8 skip / 65 no-mask, p50 2.11 s /
  p95 **3.77 s** / max 4.02 s; service RSS +3 MB and Qwen RSS +12 MB, no
  crash; the 3.77 s p95 rules out synchronous 1–2 Hz calls and misses the
  G4 p95 <1.5 s gate. Data
  `experiments/20261126-agx-orin-stack-probe/data/ds_advisor_svc500.{json,csv}`.
- Installed the experimental advisor service at
  `/opt/jcheng/sam3_advisor/server.py` on the Orin (manual start, no systemd)
  and drafted the advisory integration contract (§9.5 of the deployment
  report); no product repository was touched.
- Ran a 30-minute advisory-service soak on the Orin: 1,800 s / 180
  requests / 0 errors, 162 judge / 18 no-mask, p50 1.04 s / p95 2.32 s;
  service RSS +3 MB and Qwen RSS +7 MB (plateau), no crash. Data
  `experiments/20261126-agx-orin-stack-probe/data/ds_advisor_soak30.{json,csv}`.
- Ran a local advisory HTTP service on the Orin (SAM3 + Qwen, T1 +
  score≥0.8): 60 requests, 58 judge / 2 no-mask, p50 **2.04 s** / p95 2.08 s,
  no crash; RSS grew 1.39→2.09 GB over 220 s (longer soak needed). Summary
  `experiments/20261126-agx-orin-stack-probe/data/ds_advisor_service.json`.
- Ran the 200-frame fixed-policy stability test on the Orin (T1 + SAM3
  score≥0.8, frontA/B + wristA/B): **183 judged / 182 correct = 99.45%**,
  16/16 wrong pairs, one high-score edge false negative (f21), 30 NO_MASK +
  3 low-score skips, no reboot. CSV
  `experiments/20261126-agx-orin-stack-probe/data/ds_stability200.csv`.
- Validated the fixed judge policy on the Orin: T1 + SAM3 score≥0.8 over
  18 cases (7 easy, 7 hard negatives, 4 partials) gave **15 judged / 15
  correct**, with 3 low-score masks skipped (clear/right-edge). CSV
  `experiments/20261126-agx-orin-stack-probe/data/ds_t1gate.csv`.
- Draft investigation report `reports/20261126-sam3-sst-open-source-attempt-route.md`
  (SAM 3 in the SST post-competition repository: vendored SAM3, offline data
  chain, online stream server, prompt/judge contracts, gated weights, SAM
  License, consumer-GPU evidence, and a staged ArmPi route), with the source
  record updates in `references/perception/sam3.md` and
  `references/manipulation/sst-repo-audit.md`, and the pre-registered
  `experiments/20261126-sam3-6gb-feasibility/design.md` (MVE-0…3; not run,
  blocked on HF gated weights).
- Draft investigation report `reports/20261126-agx-orin-sam3-qwen-deployment.md`
  (Jetson AGX Orin 64GB, JetPack 6.2: Qwen3-VL-8B via llama.cpp, SAM 3.0 at
  1008 px + bf16 autocast, 19V PSU requirement, shelf calibration and
  100-frame front/wrist pipelines, judge template sensitivity), the source
  record `references/perception/jetson-agx-orin.md`, and the
  `experiments/20261126-agx-orin-stack-probe/` design/result/data (MVE-0/1/2
  run; MVE-3 partial).
- Draft investigation report `reports/20261125-lingbot-vla-sst-foreground-prompting.md`
  (LingBot-VLA 2.0 / SST foreground-prompting evaluation), eight source records
  under `references/`, and the MVE-0 desk re-analysis under
  `experiments/20261125-lingbot-sst-reanalysis/` (design, data, script, log, result).
- Draft investigation report `reports/20261125-glovla-hybrid-factorization-eval.md`
  (GloVLA geometry + local-VLA factorization assessment), self-reviewed, and the
  MVE-0 handoff-budget desk calculation under
  `experiments/20261125-glovla-handoff-budget/` (design, script, data, log, result).
- Chinese DOCX edition of the GloVLA report and a compressed local copy of the
  paper (`references/manipulation/papers/20261125-glovla.pdf`, CC BY-NC-SA 4.0),
  with the source record `references/manipulation/glovla.md`.
- Batch investigation `reports/20261125-paper-batch-mobile-manipulation.md`
  (ten 2026 papers on industrial vision, bin picking, mobile grasping and
  lightweight VLA), with ten per-paper source records under
  `references/manipulation/` and `references/perception/`; four offline MVEs
  are designed but not run. Papers 02/05/12 could not be obtained and are
  outside the batch boundary.
- Thematic source-record index `references/README.md` and a README per theme
  (`system/`, `perception/`, `mobile/`, `ops/`, `manipulation/`,
  `datasets-benchmarks/`) stating the theme scope, owner and filing rules.
- Themed report index `reports/README.md` covering the investigation reports,
  task books and experiments, with status and related artefacts.
- Piper X simulation data map (`reports/20261126-piper-x-simulation-data-map.md`),
  the source record `references/manipulation/piper-x-assets.md`, and MVE-1
  (`experiments/20261126-piper-x-gazebo-plant/`): a Gazebo Harmonic 8.15 plant
  generated from `agx_arm_urdf@680fa925` on domain 43 under `/sim/piper_x`.
  MVE-1 passes URDF load, 22 mesh paths, joint limits, controller activation and
  domain isolation; the added joint-tracking check fails for joint2/joint3, and
  neither DART nor bullet-featherstone implements SDF mimic. MVE-2…4 not run.

### Changed

- Reorganized `references/` by ecosystem theme, mirroring the product
  repositories, with `datasets-benchmarks/` for cross-cutting material; source
  records and their local PDF copies moved into the theme directories. Report,
  experiment and source-record links updated to the new paths.

## [0.1.0] — 2026-11-25

### Added

- Initial repository: the investigation protocol (`AGENTS.md`), the 13-section
  report template, and the `reports/`, `experiments/`, `references/` output
  contract.
- Repository gate (`scripts/check_repo_gate.sh`) and CI workflow `research-gate`
  checking the document set, output directories, absence of `LICENSE`, secrets,
  model weights, recorded data and files larger than 5 MB.
- Bilingual `README.md` / `README.zh-CN.md`, `ROADMAP.md`, `ACCEPTANCE.md` and
  `LICENSE-REVIEW.md` following the organization documentation standard.
