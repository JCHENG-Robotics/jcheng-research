# Manifold AI (流形空间) — WorldScape, WorldScape Policy, ManipEvent-5M

- **Type**: mixed source record. Primary: arXiv papers, GitHub source, Hugging
  Face model cards, the RoboDojo leaderboard bundle, the WorldScore leaderboard
  CSV and the WorldArena Space result files. Secondary: funding coverage and the
  company site (grade B for company facts).
- **Access date**: 2026-11-30.
- **Read scope**: full HTML of arXiv:2607.18840v3; abstracts of
  arXiv:2607.03964v1, 2602.08971v2, 2605.17912v2 and 2611.24731v2; the
  `WorldScape-Policy` repository README, tree, commit list and checkpoint READMEs;
  the Hugging Face model cards for `WorldScape-Policy-2`,
  `WorldScape-Policy-2-5` and `WorldScape-R2SI`; the READMEs of
  `Worldscape-MoE.code`, `HandWorldBench.code`, `R2SI` and `WorldArena`; the
  RoboDojo SPA bundle (505,257 B) changelog, leaderboard arrays and findings set;
  all 35 rows of the WorldScore CSV; the WorldArena Space `app.py`,
  `src/data_loader.py` and 127 video-model result JSONs with at least 10 metrics
  plus 19 policy-evaluator JSONs; the Manifold AI official site; Sina Finance,
  NetEase and Caixin funding articles.
  **Not done**: no model load or inference; no dataset download; no robot
  session; no independent RoboTwin or RoboDojo run; no browser rendering of the
  RoboDojo SPA; no legal review; `huggingface.co` direct access was refused and
  the mirror was used.

## Key URLs and versions

| Item | Version / identifier |
|---|---|
| Official site | <https://www.manifoldai.cn> — 北京流形空间科技有限公司, 京ICP备2025128832号 |
| WSP 2.0 paper | arXiv:2607.18840v3, v1 2026-07-21, v3 2026-10-20 |
| Worldscape-MoE paper | arXiv:2607.03964v1, 2026-07-04 |
| WorldArena paper | arXiv:2602.08971v2, 2026-02-11 |
| WorldArena 2.0 paper | arXiv:2605.17912v2, 2026-10-26 |
| HandWorldBench paper | arXiv:2611.24731v2, 2026-11-21 |
| RoboScape | arXiv:2506.23135 (2025), cited in WorldArena |
| WSP repo | <https://github.com/manifoldai-research/WorldScape-Policy> @ `a954cda2c619d432946e7ab533633b514f428366`, Apache-2.0, 76★, created 2026-07-16, pushed 2026-11-16 |
| WSP 2.0 weights | HF `manifoldai-research/WorldScape-Policy-2`, revision `d2d65c3b…`, lastModified 2026-10-20, Apache-2.0 |
| WSP 2.5 weights | HF `manifoldai-research/WorldScape-Policy-2-5`, lastModified 2026-11-24, Apache-2.0, `arx_x5` absolute joint control |
| WSP R2SI weights | HF `manifoldai-research/WorldScape-R2SI`, lastModified 2026-10-23, Apache-2.0, Flash/Memory checkpoints |
| Worldscape-MoE repo | <https://github.com/EmbodiedCity/Worldscape-MoE.code> @ `9ae3b8a898460c4a488d7568c7711fb0b95cabed`, Apache-2.0 |
| HandWorldBench repo | <https://github.com/EmbodiedCity/HandWorldBench.code> @ `1b56b008659da77838783436f0c77dde860de8e7`, MIT code, CC BY-NC 4.0 data |
| WorldArena repo | <https://github.com/tsinghua-fib-lab/WorldArena> @ `2da2ae253b8637ba9de3afc7bea4e087f778ee4d`, 274★, no license shown |
| R2SI repo | <https://github.com/manifoldai-research/R2SI> @ `acc271cf5dc9f80bf2edd41707beb34b602fce5f`, Apache-2.0 |
| RoboDojo bundle | `index-D1o4ttdg.js`, 505,257 B, sha256 `7fbb039c5f06ec8fd5d6571fb8190d900fdd7e12dc9a0d2e2402c1791db2f32c` |
| WorldScore CSV | 6,598 B, sha256 `a1c51fa9e6f1d4970f58293f4f648dda890a68d987f48b21ab8e61e0542adff3` |
| WorldArena Space | <https://huggingface.co/spaces/WorldArena/WorldArena> |

## Fact summary

1. **Entity and funding.** Manifold AI (北京流形空间科技有限公司) was founded in May
   2025. It completed six rounds in about a year; the June 2026 Pre-A tranche was
   "数亿元" from 国新基金, 毅峰资本 (Temasek), 北汽产投 and 芯能创投, with existing
   shareholders oversubscribing, bringing the Pre-A cumulative to "近10亿元". Media
   describe it as a world-model unicorn; no valuation is disclosed. CEO Dr. Wu Wei
   (武伟) is described as an early SenseTime core member who led the "开悟" world
   model; the NetEase article also names AirScape as a drone sub-model. The
   Tsinghua FIB-lab origin appears in funding summaries but was not confirmed on
   the official site. (B.)
2. **Product line.** WorldScape (real-time world model; the WorldScore CSV labels
   versions 0.1, 0.2 and 0.2(MoE)) and WorldScape Policy (world-action model;
   versions 2.0, 2.5-Preview). RoboScape is an earlier 2025 physics-informed world
   model cited by WorldArena; it is not the same artifact as WorldScape. (A/B.)
3. **WSP 2.0 architecture.** 5B Wan2.2 video DiT plus a Qwen3-VL-4B planner branch;
   three camera views; 20-D dual-arm action (3-D delta position, 6-D rotation, 1-D
   gripper per arm); short-term visual memory of up to four chunks; long-term event
   memory of eight chunks; four planning tokens; flow matching; three-stage
   curriculum; batch 768/128 and 50K post-training steps; no GPU count or total
   compute reported. (A.)
4. **ManipEvent-5M.** 4.89 M event segments, 744.43 K episodes, 512.14 M frames,
   4,982.81 h. Self-collected PiPER 506.60 h / 35.82 K episodes / 0.56 M segments
   at **45.0% training weight**; AgiBot World 32.53%; UMI 8.0%; EgoDex 3.0%;
   RoboMIND 0.75%; RoboCOIN 3.65%; DROID 3.07%; RoboTwin 3.94%; LIBERO 0.06%.
   EgoDex is 61% of segments but 3% of training. (A.)
5. **Event pipeline.** Normalised velocity/gripper boundary detection, VLM
   relabelling, hierarchical frame sampling (episode-level up to 16 timestamps;
   event-level up to 12 timestamps), embodied prompt constraints (end effector, target object,
   initial/final state, contact mode, failure/recovery), multi-view conflict
   priority LEFT_GRIPPER→RIGHT_GRIPPER→HEAD, Qwen3-VL-32B annotation. (A.)
6. **WSP 2.0 results.** RoboTwin 2.0 50 tasks, 100 trials each: 94.3 clean / 94.2
   randomised / 94.3 average, versus LingBot-VA 2.0 93.6, Abot-M0.5 94.1, π0.5
   79.8, π0 62.2. Clean-only C2R average 63.3%, claimed +31.9/+4.9/+23.4 points
   over π0/π0.5/Fast-WAM. Real dual-arm PiPER, 20 trials per task: folding clothes
   75%, folding box 75%, shell game 75%, stacking blocks goal 60%, stacking blocks
   video 70%, clean table 80%; fine-grained table cleaning overall 73.3%. (A for
   the claims; no external reproduction.)
7. **Repository.** Real code: `src/worldscape_policy/` (training, rollout, memory,
   WAM/Wan2.2, checkpoint), `configs/`, `evals/` (agilex, libero, robotwin2),
   `experiments/`, `recipes/`, `tests/` (~40 unit files), `third_party/RoboTwin/`.
   No `.github/` directory, so no CI. Apache-2.0. About 394 MB, mostly vendored
   RoboTwin assets. No data shipped; users bring HDF5 or LeRobot v2. (A.)
8. **Checkpoints.** WSP2-Pretrain 25.8 GB; WSP2-RoboTwin2-C2R-Auto 35.4 GB;
   WSP-RoboTwin2-C2R 25.8 GB; WSP-RoboTwin2-Full 25.8 GB. All Apache-2.0. The
   R2SI release notes say it is an inference-only bundle, the training
   commit/seed/snapshot are not recorded, and "no benchmark success rate is
   claimed by this package"; model loading does not establish simulator or
   real-robot suitability. (A.)
9. **Worldscape-MoE.** 5B Wan2.2-based video world model; unified camera, dual-arm,
   dense action-map and LIBERO control via shared + modality-specific experts;
   progressive MoE tuning; 8-GPU and 64-GPU recipes; partial dataset (5,000
   samples per modality, camera from RealEstate10K); weights "will be open-sourced
   soon"; H20 VAE-latent precompute about 50% step-time reduction. (A.)
10. **HandWorldBench.** 20,500 clips from 600+ h; 500 test clips; 7 task families;
    22 manipulation sub-categories; 11 models; 17 metrics / 6 dimensions; 153
    participants and 20,244 preference judgments; HWBScore Spearman 0.964. Code
    MIT; both datasets CC BY-NC 4.0; some baseline weights gated/non-commercial.
    (A.)
11. **WorldArena.** 16 metrics / 6 sub-dimensions; EWMScore; 14 models;
    perception-functionality gap. Code repo 274★, no license shown; test set and
    leaderboard on HF; no raw dataset in the repo. The original paper does not
    mention WorldScape; it cites RoboScape (2025) in related work. (A.)
12. **Leaderboard standings at access date.**
    - RoboDojo-Sim: changelog 2026/11/29 adds WorldScape Policy 2.5-Preview
      (42.45 / 36.05%, Manifold AI). WALL-OSS-1.0-lite is 42.59 / 34.97% — WSP
      leads the WAM/VLA entries on success rate but trails WALL-OSS on average;
      the bundle also has higher agent/unclassified rows (SOLVE 79.50/74.96,
      EmbodiedEvo 45.08/38.95) that are not WAM policies. WorldScape-R²SI is an
      agent-track entry
      at 46.58 / 39.35% (generalizationStd 46.62/40.33, generalizationRand
      39.28/31.33, precision 23.51/15.5, long-horizon 51.48/34.25, memory
      65.78/63.67, open 49.16/47.5). Neither WorldScape entry is in the bundle's
      findings/asterisk set. (A.)
    - WorldScore: WorldScape-0.1 (2026-04-08) 80.76/73.18; WorldScape-0.2
      (2026-05-24) 81.37/73.62; WorldScape-0.2(MoE) (2026-07-13) 85.13/76.23.
      Each was #1 Static and #1 Dynamic among rows up to its date. At the latest
      snapshot, UniWorld-View (85.53/76.09, 2026-07-23) is #1 Static and
      WorldScape-0.2(MoE) is #2; WorldScape-0.2(MoE) remains #1 Dynamic (76.23 vs
      76.09). The CSV labels the rows "Open
      Source" and "Sampled by/Evaluated by: WorldScape Team"; `worldscape.io` is
      dead. (A for the CSV; C for the "open source" label.)
    - WorldArena: WorldScape v0.2 policy-evaluator 0.9953, #1 of 19 policy-evaluator
      result files. Its 15 video-quality metrics average about 68.3; a
      recomputation over 127 result files with ≥10 metrics places it around rank
      44. The Space's own app computes EWMScore, so this rank is approximate.
      `"open_source": "no"` in the result JSON. (A for the file; C for the rank.)
13. **Contradictions to preserve.** (a) WorldScore says "Open Source", WorldArena
    says `open_source: "no"`, and no WorldScape world-model weights were found.
    (b) WSP 2.5 and R2SI are `arx_x5` RoboDojo checkpoints, not PiPER X. (c) The
    RoboTwin 94.3% and the RoboDojo-Sim 36.05% are both true but measure different
    suites. (d) R2SI is an agent harness that can call WSP policies, not a pure
    policy; its agent-track score is not a WAM score. (e) The paper has no
    limitations section and no compute reporting. (A/C.)
14. **What was not available.** ManipEvent-5M download; WorldScape world-model
    weights; a PiPER X single-arm checkpoint; a public training-data licence
    statement; an external reproduction; a rendered RoboDojo leaderboard; direct
    Hugging Face access (mirror used).

## Cross-theme links

- [RoboDojo protocol / Mibot-RUA record](../datasets-benchmarks/robodojo-mibot-rua.md)
  — the agent-track rules and the 2026-11-27 bundle; this record uses the
  2026-11-30 bundle.
- [RoboTwin 2.0 record](../datasets-benchmarks/robotwin-2.md) — the suite used for
  the 94.3% claim.
- [LeRobot v3 data integrity](../datasets-benchmarks/lerobot-v3-data-integrity.md)
  — the dataset format WSP accepts.
