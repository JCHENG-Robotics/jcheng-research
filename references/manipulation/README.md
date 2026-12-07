# Manipulation（操作）

Theme owner: [`jcheng-manipulation`](https://github.com/JerichoCheng/jcheng-manipulation)
(frozen v1.0.0 baseline) plus the ArmPi Ultra arm and gripper. Motion still
executes only through `jcheng-system` `ExecuteMotion`; a source filed here never
grants motion authority.

Scope: VLA models and training, action chunking, grasp and handoff, arm and
gripper control strategies, adapting learned policies to the 5-DoF platform.

| Record | Source | Access | Local copy |
|---|---|---|---|
| [glovla.md](glovla.md) | GloVLA (arXiv:2609.06256) | 2026-11-25 | [papers/20261125-glovla.pdf](papers/20261125-glovla.pdf) |
| [lingbot-vla-v2.md](lingbot-vla-v2.md) | LingBot-VLA 2.0 (arXiv:2607.06403) | 2026-11-25 | — |
| [vp-vla.md](vp-vla.md) | VP-VLA (arXiv:2603.22003) | 2026-11-25 | [papers/20261125-vp-vla.pdf](papers/20261125-vp-vla.pdf) |
| [vla-robustness-and-alternatives.md](vla-robustness-and-alternatives.md) | LIBERO-Plus, RTC, SAM2Act, DP3, π0 | 2026-11-25 | — |
| [fine-tuning-and-judge-bias.md](fine-tuning-and-judge-bias.md) | ULMFiT; LLM-as-a-judge bias | 2026-11-25 | — |
| [sst-repo-audit.md](sst-repo-audit.md) | `YzmYalier/Lingbot-Challenge-SST` audit | 2026-11-25 | — |
| [coal-gangue-residual-grasp.md](coal-gangue-residual-grasp.md) | Coal gangue bounded residual grasp (Sensors 2026, 26, 7230) | 2026-11-25 | — |
| [ros2smolvla.md](ros2smolvla.md) | ROS2SmolVLA (arXiv:2608.23320) | 2026-11-25 | — |
| [cracking-mobile-manipulation.md](cracking-mobile-manipulation.md) | Cracking Mobile Manipulation (arXiv:2610.19600) | 2026-11-25 | — |
| [panovla.md](panovla.md) | PanoVLA (arXiv:2608.02257) | 2026-11-25 | — |
| [visibility-aware-mobile-grasping.md](visibility-aware-mobile-grasping.md) | Visibility-Aware Mobile Grasping (arXiv:2605.02487) | 2026-11-25 | — |
| [pickalo-bin-picking.md](pickalo-bin-picking.md) | Pickalo (Robotics 2026, 15(10), 197) | 2026-11-25 | — |
| [lightweight-grocery-mobile-manipulator.md](lightweight-grocery-mobile-manipulator.md) | Grocery pick-and-pack (Sensors 2026, 26(9), 2860) | 2026-11-25 | — |
| [3d-bin-picking-review.md](3d-bin-picking-review.md) | 3D vision bin-picking review (Appl. Sci. 2026, 16(22), 11254) | 2026-11-25 | — |
| [piper-x-assets.md](piper-x-assets.md) | AgileX Piper X official/community repositories and simulation assets | 2026-11-26 | — |
| [rlinf-piper-pico.md](rlinf-piper-pico.md) | RLinf real-world teleop/data collection + PICO VR + AgileX Piper/Piper X | 2026-11-26 | — |
| [contact-harness.md](contact-harness.md) | Contact Harness (arXiv:2611.29377) + `NTUMARS/Contact-Harness` | 2026-11-28 | — |
| [smolvla-tensorrt.md](smolvla-tensorrt.md) | SmolVLA `lerobot/smolvla_base` + TensorRT 11.4.1 / lerobot 0.7.1 / transformers 5.22.2 (source record) | 2026-11-29 | — |
| [nanoastra.md](nanoastra.md) | nanoAstra (arXiv:2611.29338) + `Hugo-AGI/nanoAstra` | 2026-11-30 | — |
| [manifold-ai-worldscape.md](manifold-ai-worldscape.md) | Manifold AI / WorldScape Policy 2.0, ManipEvent-5M, WorldArena/WorldScore/RoboDojo | 2026-11-30 | — |
| [xiaomi-robotics-u1.md](xiaomi-robotics-u1.md) | Xiaomi-Robotics-U1 / U1-ScanAR (arXiv:2612.01730v1, repo @ `47cac37f`) | 2026-12-02 | — |
| [piper-x-sim-sync-v11.md](piper-x-sim-sync-v11.md) | 5090 owner working tree: Piper X v1.1 finger / wrist-camera / tray sync (`wyt/piper_kit/runs/sim_sync_09`) | 2026-12-03 | — |
| [piper-x-rlt.md](piper-x-rlt.md) | 5090 owner working tree: π₀.₅ + RL-token stage 1 (`~/rjx/rlt_piper_x`, no git history) | 2026-12-03 | — |
| [piper-x-rlt-thor.md](piper-x-rlt-thor.md) | ums-piper owner working tree: π₀.₅ + RL-token stage 2 on Thor, 7-D single arm / 2 cameras (`~/piper_RLtoken`, no git history) | 2026-12-06 | — |
| [piper-v11-replay.md](piper-v11-replay.md) | 5090 owner working tree: 1124-100 replay root cause (action–state gap) and the 64/101 baseline | 2026-12-03 | — |
| [piper-v11-sim-sync.md](piper-v11-sim-sync.md) | 5090 owner working tree: v1.1 sim-sync evidence (finger/camera/tray + B12 placement) | 2026-12-03 | — |
| [hexashell.md](hexashell.md) | HexaShell (arXiv:2610.23479, versioned repo and official evaluations) | 2026-12-07 | — |
| [pixel-code-policy.md](pixel-code-policy.md) | Pixel Code Policy (arXiv:2611.40331v1, repo @ `40cc4d5e`) + JCHENG retention/replay/skill sources | 2026-12-07 | — |
| [20261207-evovla-stage-hallucination.md](20261207-evovla-stage-hallucination.md) | EvoVLA (arXiv:2511.16166) + `AIGeeksGroup/EvoVLA` (MIT); stage hallucination and self-evolving VLA | 2026-12-07 | — |

Cross-theme records used by this theme:
[SAM 3](../perception/sam3.md) (perception),
[RoboTwin 2.0](../datasets-benchmarks/robotwin-2.md),
[LeRobot v3.0 data integrity](../datasets-benchmarks/lerobot-v3-data-integrity.md) and
[competition rules](../datasets-benchmarks/competition-rules.md) (datasets-benchmarks).

Filing and naming rules: [references/README.md](../README.md).
