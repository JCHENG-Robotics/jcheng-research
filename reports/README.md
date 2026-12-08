# Reports — indexed by theme

Reports stay flat and date-named (`reports/YYYYMMDD-<slug>.md`) so their identity
does not change; this index is the themed view over them. It records metadata
only — each report keeps its own status, evidence grades and conclusions, and a
draft is never upgraded by appearing here. Themes follow
[references/README.md](../references/README.md) and the product repositories.

## Investigation reports

| Report | Theme | Decision it informs | Status | Related experiment |
|---|---|---|---|---|
| [LingBot-VLA 2.0 / SST foreground-prompting evaluation](20261125-lingbot-vla-sst-foreground-prompting.md) | manipulation | whether to adopt the RoboTwin post-training recipe: foreground prompting, module learning rates, data repair | draft; review pending | [MVE-0 desk re-analysis](../experiments/20261125-lingbot-sst-reanalysis/result.md) |
| [GloVLA factorization assessment](20261125-glovla-hybrid-factorization-eval.md) | manipulation | whether to adopt the geometry-move + local-VLA factorization; GPU and demo prerequisites | reviewed (self-review only); independent review pending | [MVE-0 handoff budget](../experiments/20261125-glovla-handoff-budget/result.md) |
| [10-paper mobile-manipulation batch assessment](20261125-paper-batch-mobile-manipulation.md) | manipulation (cross: perception, mobile) | which segmentation/6D-pose/VLA components to prototype offline; what to reject or defer | reviewed (self-review only); independent review pending | MVE-0…3 designed in §11; not run |
| [SAM 3 in the SST open-source repo + ArmPi attempt route](20261126-sam3-sst-open-source-attempt-route.md) | perception | whether/how to adopt SAM3-class open-vocabulary segmentation: offline-first route, 6 GB gates, fallback to SAM2.1 | draft; review pending | [MVE-0…3 designed](../experiments/20261126-sam3-6gb-feasibility/design.md); not run |
| [AGX Orin SAM3 + Qwen deployment](20261126-agx-orin-sam3-qwen-deployment.md) | perception | whether AGX Orin is the SAM3+Qwen host, which stack/model size, and what to probe first | draft; Qwen3-VL-8B + SAM3 3.0 run; shelf calibration and 100-frame pipelines; judge template-sensitive (fix T1+score>=0.8; 18-case 15/15; 200-frame 182/183 = 99.45%, 1 edge FN); advisory service 30-min soak 180 req, 0 error, RSS +3 MB; 500-request test 0 error, p95 3.77 s (G4 p95<1.5 s not met), RSS +3 MB; 500 unique frames over laptop→Orin Wi-Fi 0 error, p50 2.15 s / p95 3.74 s, RSS plateau; two-camera 1 Hz capacity 0.519 req/s, 30% processed, p50 4.44 s | [MVE-0/MVE-1/MVE-2 run; MVE-3 partial; MVE-4 partial](../experiments/20261126-agx-orin-stack-probe/result.md) |
| [Piper X simulation data map](20261126-piper-x-simulation-data-map.md) | manipulation | which GitHub assets to pin, where they belong, and whether to open a CAN profile contract | draft; review pending | [MVE-0 asset materialisation; MVE-1 run](../experiments/20261126-piper-x-gazebo-plant/result.md) — MVE-1 has an open joint2/3 tracking failure; MVE-2…4 designed, not run |
| [RLinf PICO→Piper X data-collection assessment](20261126-rlinf-piper-pico-data-collection.md) | manipulation | whether RLinf is a viable PICO VR data-collection path for the AgileX Piper X, and what must be built/verified before a hardware session | draft; review pending | [MVE-0…3 designed](../experiments/20261126-rlinf-piper-pico-mve/design.md); not run |
| [Ultralytics repository review](20261126-ultralytics-repository-review.md) | perception | whether to keep Ultralytics as the perception detector backend/training tool, and under which license, version and runtime boundary | draft; review pending | [MVE-1…3 designed](../experiments/20261126-ultralytics-runtime-audit/design.md); not run |
| [Mibot-RUA on the RoboDojo agent track](20261127-mibot-rua-robodojo-agent-track.md) | datasets-benchmarks (cross: manipulation) | whether Mibot-RUA is a Xiaomi VLA signal, a rule-flagged single-seed agent result, or a reproducible reference; which RoboDojo protocol rules to adopt | draft; review pending; MVE-0 (metric recomputation) and MVE-1 (task-routing/priors audit) pass; MVE-2 (RoboDojo reproduction) and MVE-3 (benchmark protocol audit) not run | none — MVEs are in-report; no experiment directory yet |
| [Eden (embodied-ai-nexus) Genesis-based robot-learning framework](20261128-eden-genesis-robot-learning-framework.md) | datasets-benchmarks (cross: manipulation, simulation) | whether Eden is an offline training/simulation tool, a design reference only, or rejected for the fixed-cell Piper program; how it maps to the L2/L3 boundaries | draft; review pending; provenance corrected (Genesis application-layer example, not a Genesis-org release); MVE-0 (Piper URDF + 256-env training + ONNX on 6 GB) designed in §11, not run | none — MVE-0 is in-report; no experiment directory yet |
| [ERCS / JCR-MMR-002 event stream — what to absorb into JCHENG](20261203-ercs-jcr-mmr-002-event-stream.md) | system (cross: datasets-benchmarks) | whether to adopt Episode identity + consumer-ACK + unacked-blocks-next + buffer-full fail-closed recording semantics, and whether a producer spool is warranted | draft; review pending | MVE in §11 (two consumers + SIGKILL); not run |
| [Contact Harness — frozen-VLM contact-rich manipulation](20261128-contact-harness.md) | manipulation | whether to adopt, borrow or reject Contact Harness for contact-rich manipulation, and which part (if any) to prototype first | draft; review pending | MVE-0 (Contact-4 sim smoke test) and MVE-1 (harness-to-gateway mapping) designed in §11; not run |
| [RoboUniverse-10K agent-benchmark assessment](20261128-robouniverse-10k-agent-benchmark.md) | datasets-benchmarks (cross: manipulation) | whether to adopt RoboUniverse-10K as an offline coding-agent benchmark, a Piper Isaac Sim asset source, or a design reference only | draft; review pending; MVE-0 partial (one Franka package audited, S), MVE-1/2 not run (no ≥24 GB GPU) | none — MVEs are in-report |
| [SmolVLA TensorRT fp16 attention/RoPE and 5-step denoising](20261129-smolvla-trt-fp16-attention.md) | manipulation | which Orin engine to use as the default (10-step fp16-attention 99.4 ms vs old 105.5 ms), whether to accept 5-step denoising (82.9 ms; action delta 0.12–0.14 max), and whether to split prefix/step engines with per-step CUDA graphs (0 gain) | draft; review pending; 10-step 5.9% faster with ≤0.011 bf16 max_abs; 5-step built, not default; split rejected | [SmolVLA TRT experiment](../experiments/20261129-smolvla-trt/result.md) |
| [nanoAstra — VLM semantic-action release assessment](20261130-nanoastra-vlm-manipulation.md) | manipulation | whether to adopt, borrow or reject nanoAstra for the Piper X fixed-cell program, and which part (if any) to prototype first | draft; review pending; headline 17.8% is the paused protocol and simulation-only; closed-loop 11.2%/12.9% use a simulated H20 latency model; no real-robot experiment or ablation | [MVE-0 primitive expressiveness audit](../experiments/20261130-nanoastra-primitive-audit/design.md) designed, not run; MVE-1 (prompt-only 9B probe) blocked |
| [Manifold AI (流形空间) WorldScape / WorldScape Policy assessment](20261130-manifold-ai-worldscape-policy.md) | manipulation (cross: datasets-benchmarks) | whether Manifold AI's open-weight WAM and event-grounded data pipeline are a reference for the PiPER X cell or a deployable component; which part (if any) to pilot offline | draft; review pending; MVE-0 (event labels), MVE-1 (checkpoint load + 7-D adapter) and MVE-2 (small fine-tune vs BC) designed in §11, not run | none — MVEs are in-report |
| [Time quality and clock domains for perception inputs](20261202-time-quality-and-clock-domains.md) | perception (cross: system) | whether to carry timestamp quality/uncertainty in perception now, and which C3 observation-mask / C4 media-reference shape to propose without changing `jcheng-interfaces` | draft; review pending; MVE-0 unit behavior run (17 tests); MVE-1…3 designed in §11, not run | MVE-0 in-report (run); no experiment directory yet |

| [Xiaomi-Robotics-U1 — multi-view editing data engine](20261202-xiaomi-robotics-u1.md) | manipulation (cross: datasets-benchmarks, perception) | whether to use U1-generated multi-view edits for PiPER-cell data augmentation, defer until a smaller/validated variant, or reject it | draft; review pending; MVE-0 (2-view coherence) and MVE-1 (SmolVLA augmentation) designed in §11, not run | none — MVEs are in-report |
| [Historical experience mining and integration — JCR-MMR-002 dual-arm corpus](20261203-hxm-historical-experience.md) | datasets-benchmarks (cross: manipulation, system) | whether the legacy JCR-MMR-002 corpus is a reusable asset: data truth, primitive grammar, action/visual learning, runtime compatibility and cross-embodiment limits | draft; self-review only; independent review passes all checks; CV beats neural at h8, ACT underfit, SE(3) orientation fails | HXM-20261202 + HXI-20261203 in `jcheng-learning`
| [JCR-MMR-002-AGX instruction-grasp absorption](20261203-jcr-mmr-002-instruction-grasp-absorption.md) | system (cross: manipulation, learning) | whether to absorb the JCR-MMR-002-AGX instruction-grasp delivery and what remains restricted | draft; reference absorption; docs sanitized; real robot not verified | [20261031-jcr-mmr-002-instruction-grasp-agx](../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/README.md) |
| [Skill contract, replay and cross-embodiment — Generation-1](20261206-skill-contract-generation1.md) | datasets-benchmarks (cross: manipulation, system, perception) | whether the Generation-1 contract, traditional providers and replay corpus are a sound basis for offline provider development and a hardware-validation plan | draft; review pending; 207 tests, 8 replay matches / 0 regressions / 4 replay-only; no hardware | [MVE-0 false success](../experiments/20261206-skill-false-success/design.md) designed, not run |

| [OCU Generation-1 — offline capability, retrieval and evidence](20261206-ocu-offline-capability-and-retrieval.md) | datasets-benchmarks (cross: system, manipulation) | whether the OCU offline capability is ready for a separately authorized real-robot session; records the negative retrieval result and NOT_READY hypotheses | draft; review pending; all work offline | [OCU-B01 design/result](../experiments/20261206-ocu-b01-retrieval/result.md) |
| [OCU real-robot validation plan](20261206-ocu-real-robot-validation-plan.md) | system (cross: manipulation) | the checklist a future supervised session must satisfy; not executed and not an authorization | draft; not executed | none |
| [OCU reproducibility guide](20261206-ocu-reproducibility.md) | datasets-benchmarks | exact offline commands, SHAs, seeds and known non-reproducible items | draft; commands exercised locally | [OCU-B01](../experiments/20261206-ocu-b01-retrieval/result.md) |
| [HexaShell — cross-device skill reuse and physical verification](20261207-hexashell.md) | manipulation (cross: datasets-benchmarks, system, perception) | which design patterns to adopt and how to test transfer, bounded orchestration and tray seating | draft (2026-12-07); review pending; MVE-0/MVE-1 run offline; tray partition-aware validator and blind sampling pack run; formal blind_real 0; no hardware | [MVE-0 result](../experiments/20261207-hexashell/result.md), [MVE-1 result](../experiments/20261207-hexashell-transfer/result.md), [tray acceptance result](../experiments/20261207-piper-tray-acceptance/result.md); regression 2/2, synthetic 12/12 + 9/9, pilot real-invalid 2, readiness not_met |
| [EvoVLA stage evidence — temporal verification on the PiPER X tray replay](20261207-evovla-stage-evidence.md) | manipulation (cross: datasets-benchmarks, system, perception) | whether a deterministic stage-evidence gate is ready for the PiPER verification path, and whether any supermarket/ore/visual-scoring promotion can proceed | draft (2026-12-07); review pending; historical replay; formal inconclusive (0 positives / 5 negatives / 0 independent labels); exploratory A 5/5, B 2/5, C 0/5 false advance; C negative coverage 4/5; follow-up: spatial-only reproduces C 6/6, temporal-only 0/6, invalid-input guards; MVE-2 import/validation entry, 3/3 constructed cases pass, no hardware | [MVE-1](../experiments/20261207-evovla-stage-evidence/result.md) / [follow-up](../experiments/20261207-evovla-stage-evidence/result_followup.md) / [MVE-2](../experiments/20261207-evovla-stage-evidence/result_mve2.md) |

Chinese edition: [GloVLA report DOCX](20261125-glovla-hybrid-factorization-eval.zh-CN.docx);
the Markdown report remains the traceable version.

## Task books and experiments

| Document | Theme | State | Report |
|---|---|---|---|
| [VP-VLA ArmPi task book](../experiments/20261125-vp-vla-armpi/design.md) | manipulation | pre-registered design; not run | none yet |
| [LingBot/SST MVE-0 re-analysis](../experiments/20261125-lingbot-sst-reanalysis/result.md) | manipulation | desk re-analysis run 2026-11-25 | LingBot-VLA / SST report above |
| [GloVLA handoff-budget MVE-0](../experiments/20261125-glovla-handoff-budget/result.md) | manipulation | desk calculation run 2026-11-25 | GloVLA report above |
| [Piper X Gazebo plant MVE-1](../experiments/20261126-piper-x-gazebo-plant/result.md) | manipulation | run 2026-11-26; A1–A5/A7 pass, A6 fails on joint2/joint3; mimic structural only | Piper X report above |
| [RLinf PICO→Piper X MVE-0…3](../experiments/20261126-rlinf-piper-pico-mve/design.md) | manipulation | pre-registered design; not run | RLinf report above |
| [Ultralytics runtime audit MVE-1…3](../experiments/20261126-ultralytics-runtime-audit/design.md) | perception | pre-registered design; not run | Ultralytics report above |
| [SAM3 6 GB feasibility MVE-0…3](../experiments/20261126-sam3-6gb-feasibility/design.md) | perception | pre-registered design; not run (MVE-0 blocked on HF gated weights) | SAM3 / SST report above |
| [AGX Orin stack probe MVE-0…4](../experiments/20261126-agx-orin-stack-probe/design.md) | perception | MVE-0/1/2 run; MVE-3 partial; judge template sensitivity found | AGX Orin report above |
| [SmolVLA TRT fp16 attention / 5-step](../experiments/20261129-smolvla-trt/result.md) | manipulation | MVE-1…4 run 2026-11-29; 10-step 99.41 ms, 5-step 82.93 ms (not default), CUDA graph 0 gain | SmolVLA report above |
| [nanoAstra primitive expressiveness audit MVE-0](../experiments/20261130-nanoastra-primitive-audit/design.md) | manipulation | pre-registered design; not run (dataset on Orin; MVE-1 blocked on a 9B serving host) | nanoAstra report above |
| [JCR-MMR-002-AGX instruction-grasp delivery docs](../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/README.md) | system (cross: manipulation) | docs absorbed 2026-12-03; no re-run | JCR-MMR-002-AGX absorption report above |
| [Skill false-success MVE-0](../experiments/20261206-skill-false-success/design.md) | datasets-benchmarks (cross: manipulation) | pre-registered design; not run | Generation-1 report above |
| [HexaShell MVE-0 tray seating](../experiments/20261207-hexashell/result.md) | manipulation | run 2026-12-07; 14 curated attempts, 6 executed places, 5 false successes, 0 confirmed seated; inconclusive vs 20/20/10 | [HexaShell report](20261207-hexashell.md) |
| [HexaShell MVE-1 transfer](../experiments/20261207-hexashell-transfer/result.md) | manipulation (cross: datasets-benchmarks) | deterministic mock baseline run 2026-12-07; 4/4 groups, 40/40 normal, 12/12 skill resolutions; H1 partial; Agent not run | [HexaShell report](20261207-hexashell.md) |
| [PiPER X tray blind acceptance](../experiments/20261207-piper-tray-acceptance/result.md) | manipulation (cross: perception, system) | run 2026-12-07 round 3; formal blind_real 0 → not_evaluable; regression 2/2 TN; historical 6 invalid; synthetic 12/12 + 9/9; pilot 2 real invalid (1 rejected); sampling pack; readiness not_met | [HexaShell report](20261207-hexashell.md) |
| [EvoVLA stage-evidence MVE-1](../experiments/20261207-evovla-stage-evidence/design.md) | manipulation (cross: datasets-benchmarks) | exploratory replay run 2026-12-07; formal inconclusive; C 0/5 vs B 2/5 false advance | [EvoVLA stage-evidence report](20261207-evovla-stage-evidence.md) |
| [EvoVLA MVE-2 import entry](../experiments/20261207-evovla-stage-evidence/result_mve2.md) | manipulation (cross: datasets-benchmarks) | offline constructed acceptance 3/3; mixed denominator fixture; no hardware | [EvoVLA stage-evidence report](20261207-evovla-stage-evidence.md) |
| [EvoVLA MVE-2 pre-collection hardening](../experiments/20261207-evovla-stage-evidence/result_mve2_precollection.md) | manipulation (cross: datasets-benchmarks) | offline counterexample regression; mixed denominator 11 inputs; 3/3 constructed; 9 MVE-1 artifacts byte-identical; no hardware | [EvoVLA stage-evidence report](20261207-evovla-stage-evidence.md) |

## Themes with no report yet

- [system/](../references/system/README.md) — the JCR-MMR-002-AGX absorption report
  exists (see above); no other investigation report yet.
- [mobile/](../references/mobile/README.md) — LiDAR, ICP odometry, SLAM, Nav2; no
  investigation report yet.
- [ops/](../references/ops/README.md) — probes, watchdog, self-healing; no
  investigation report yet.
- [datasets-benchmarks/](../references/datasets-benchmarks/README.md) —
  cross-cutting; standalone report:
  [RoboUniverse-10K agent-benchmark assessment](20261128-robouniverse-10k-agent-benchmark.md)
  and [Mibot-RUA on the RoboDojo agent track](20261127-mibot-rua-robodojo-agent-track.md);
  also cited by the manipulation reports.

| [OCU-B01 cross-episode retrieval](../experiments/20261206-ocu-b01-retrieval/result.md) | datasets-benchmarks (cross: manipulation) | run 2026-12-06; H1 not supported (ZOH beats retrieval); failure/phase NOT_READY | OCU report above |
| [OCU Generation-1 audit](../experiments/20261206-ocu-g1-audit/capability-matrix.json) | datasets-benchmarks | capability matrix and baseline SHAs/tests, 2026-12-06 | OCU report above |

## Adding a report

1. Start from `templates/research-report.md` and save it as
   `reports/YYYYMMDD-<slug>.md`.
2. Add a row under the matching theme with the decision it informs and its
   status; file its source records under `references/<theme>/`.
3. Register any experiment as `experiments/YYYYMMDD-<slug>/` and link it from the
   row.
