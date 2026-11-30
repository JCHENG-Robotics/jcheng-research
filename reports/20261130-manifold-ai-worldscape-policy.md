# Manifold AI (流形空间): WorldScape, WorldScape Policy and the ManipEvent-5M data strategy

> Report status: **draft**. Date: 2026-11-30.
> Author: ZCode research agent. Reviewer: pending.
> Decision this informs: whether Manifold AI's WorldScape Policy and its
> event-grounded data pipeline are a credible reference for the JCHENG fixed-cell
> PiPER X program, and which part (if any) should be piloted offline.
> Research boundary: public web, arXiv abstract/HTML pages, the GitHub API,
> `raw.githubusercontent.com`, the Hugging Face mirror (`huggingface.co` itself is
> unreachable from this host), the RoboDojo single-page-application bundle, the
> WorldScore leaderboard CSV and the WorldArena Hugging Face Space. No model was
> loaded or run; no dataset was downloaded; no robot session was performed; no
> legal or license review was performed. The company's own site is a minimal
> one-page site and most company facts come from funding coverage (grade B).

## 01. Executive Summary

**Manifold AI (北京流形空间科技有限公司) is a Beijing world-model startup, not a
robot vendor.** It was founded in May 2025, raised six rounds in about a year
(Pre-A cumulative "nearly RMB 1 billion", company described as a unicorn), and is
led by Dr. Wu Wei (武伟), an early SenseTime core member who led the "开悟" world
model. The technical story is a world model (WorldScape) used as a pretraining
foundation for a world-action model (WorldScape Policy, WSP), plus a large
event-annotated manipulation corpus (ManipEvent-5M). (B for company facts; A for
the arXiv papers and repositories.)

**The most reproducible artifact is the policy code, not the data or the world
model.** `manifoldai-research/WorldScape-Policy` is a real Apache-2.0 codebase
(training, evaluation, RoboTwin/AgileX adapters, roughly 40 unit-test files) with
Apache-2.0 checkpoints on Hugging Face: a 25.8 GB pretrained checkpoint and
RoboTwin post-trained 25.8–35.4 GB checkpoints. There is **no CI** in the
repository. ManipEvent-5M is described in the paper but has no download; the
WorldScape world model itself was not found as downloadable weights; and the
2.5-Preview / R2SI checkpoints are RoboDojo-specific **ARX X5** policies, not
PiPER X policies. (A for the repository and model cards; A for the absence of a
dataset release within the inspected artifacts.)

**The benchmark claims are real but track-specific.** The paper's RoboTwin 2.0
number is 94.3% average success (self-reported, 50 tasks, 100 trials per task).
On the independent RoboDojo-Sim board (2026-11-29 changelog), WorldScape Policy
2.5-Preview scores **42.45 average / 36.05% success**; WALL-OSS-1.0-lite scores
42.59 / 34.97%, so WSP leads on success rate but not on average. Higher rows in
the same bundle (SOLVE 79.50/74.96, EmbodiedEvo 45.08/38.95) are agent or
unclassified entries, not WAM policies. On WorldScore, the WorldScape
entries were ranked first on both Static and Dynamic when each was added; in the
latest CSV snapshot WorldScape-0.2(MoE) is first on Dynamic (76.23) and second on
Static (85.13 vs 85.53). On WorldArena, the "#1" claim holds, in the current Space snapshot, only for the
**policy-evaluator sub-track** (99.53, rank 1 of 19 result files); the same model's
overall EWMScore (the Space's 15-metric average) is about 68.3, which our
recomputation places around rank 44 of 127 result files. (A for the leaderboard data; C for the recomputed
WorldArena rank.)

**Recommendation: adopt the data-engineering discipline, not the policy as a
deployable component.** The transferable assets for JCHENG are (1) the
event-segmentation and hierarchical-captioning pipeline, (2) the explicit
multi-view/embodiment metadata and staged-training recipe, and (3) the benchmark
discipline of reporting track, metric, seeds and artifact release. The WSP 2.0
checkpoint is a 5B video DiT plus a 4B VLM planner with a 20-D dual-arm action
space; it does not fit an RTX 3060 (6–12 GB) in full precision, it has no
single-arm PiPER X checkpoint, and its live path (`AGILEX_TRANSPORT=manifold`) is
outside the JCHENG `ExecuteMotion`/lease/stop-latch boundary. **Do not** put it on
the robot, do not treat the RoboTwin 94.3% or the RoboDojo agent score as JCHENG
capability evidence, and do not describe WorldScape as open source. (C for the
hardware fit; A for the architecture and action-space facts.)

**Main risk.** The company's public narrative compresses four different things —
a world model, a policy, a dataset, and an agent harness — into one "world model
company" story. The evidence for each has a different status: policy code/weights
are open (Apache-2.0), the dataset is closed, the world model is not publicly
downloadable, and the strongest leaderboard number (WorldArena 99.53) is a
policy-evaluator sub-score, not an overall world-model score. Mixing them produces
an inflated capability claim. (A/C.)

## 02. Research Questions

The request was "调研一下 Manifold AI" with no further scope. The name resolves to
at least two unrelated entities:

- **Manifold AI / 流形空间** (Beijing Liuxing Space Technology Co., Ltd.), the
  world-model/embodied-AI company examined here.
- **Manifold** (`manifold.ai`), a US life-sciences data platform, unrelated to
  robotics and excluded.

Sub-questions:

1. **Entity**: who is behind Manifold AI, when was it founded, how is it funded,
   and what is the product line?
2. **Artifacts**: what is actually released — code, weights, data, licenses — and
   what is only claimed?
3. **Technical claims**: what does WorldScape Policy 2.0 do, what are its
   assumptions, and what do the ablations support?
4. **Benchmark claims**: which leaderboards, which tracks, which metrics, and are
   the numbers independently reproducible?
5. **Fit**: what, if anything, transfers to JCHENG's PiPER X single-arm fixed
   cell, Pi 5 + RTX 3060 host, ROS 2 Humble/Jazzy split, and `jcheng-system`
   safety boundary?

Constraints: no robot motion, no vendor-code copying, no model weights in git, no
private-plan material, and no claim of hardware validation from this repository.
Deliverable: this report plus a source record under `references/manipulation/`.

## 03. Current System Analysis

JCHENG is a fixed-cell, single-arm program, not a dual-arm lab platform:

- **Arm**: AgileX PiPER X, 6 joints plus a prismatic gripper; the learning
  repository's M3 plan defines a `50 × 7` absolute-joint proposal (six joints in
  rad plus gripper in metres). `jcheng-learning/docs/m3/00-PLAN.md:36`.
- **Data**: `jcheng.dataset.v1` separates commanded from measured state; own-real
  data must carry `truth_source=bus_read`, calibration identifiers and an operator
  authorization reference. `jcheng-learning/docs/m1/04-DATA-CONTRACT.md:137,
  350, 356`; `docs/DATA.md:61`. The current own-real corpus is on the order of
  tens of episodes, not thousands of hours (project collection guidance; C); the
  guidance targets 30–50 valid episodes with a full open→close→transport cycle.
- **Policy path**: M3 is a ROS-free, fail-closed proposal core; it does not load a
  model, join DDS, hold a lease or touch a device. Its input is a measured
  observation; its output is a bounded intent proposal. `jcheng-learning/docs/m3/00-PLAN.md:1-30`;
  `jcheng-learning/capability.yaml` keeps `safety.class: offline`.
- **Motion authority**: only `jcheng-system`'s `ExecuteMotion` moves the arm; the
  system layer applies lease, deadman, limits and the stop latch. A learned policy
  may propose, never execute.
- **Compute**: operator laptop with an RTX 3060; the robot is a Pi 5 (8 GB). The
  policy nodes are meant to run on the laptop/container, not on the Pi.
- **Benchmark**: `jcheng-benchmark` is an offline, read-only JSONL harness; it
  does not join DDS or command motion, and no suite result ships with it.

This matters because WSP 2.0 is a **dual-arm, 20-D, three-view, 5B+4B** system
trained on 4,982.81 hours. The JCHENG cell is a **single-arm, 7-D, fixed-cell**
system with tens of episodes. The gap is not a tuning detail; it is an
embodiment, data-scale and compute gap.

## 04. Research Methodology

Search terms: `Manifold AI`, `流形空间`, `WorldScape`, `WorldScape Policy`,
`ManipEvent-5M`, `Worldscape-MoE`, `WorldArena`, `HandWorldBench`, `RoboScape`,
`RoboDojo`, `WorldScore`, plus author names (`Wei Wu`, `Haisheng Su`, `Chen Gao`,
`Yong Li`) and repository names.

Sources and read scope:

| Source | Version / identifier | What was read |
|---|---|---|
| WorldScape Policy 2.0 paper | arXiv:2607.18840v3, 2026-10-20 | Full HTML: method, data table, results, ablations |
| Worldscape-MoE paper | arXiv:2607.03964v1, 2026-07-04 | Abstract; repository README |
| WorldArena paper | arXiv:2602.08971v2, 2026-02-11 | Abstract; ar5iv HTML search |
| WorldArena 2.0 paper | arXiv:2605.17912v2, 2026-10-26 | Abstract |
| HandWorldBench paper | arXiv:2611.24731v2, 2026-11-21 | Abstract; repository README |
| RoboScape | arXiv:2506.23135 (2025) | Cited in WorldArena, not read in full |
| `manifoldai-research/WorldScape-Policy` | `a954cda2c619d432946e7ab533633b514f428366` | README, tree, commits, model cards |
| `manifoldai-research/WorldScape-Policy-2` (HF) | revision `d2d65c3b…`, 2026-10-20 | API metadata, checkpoint READMEs |
| `manifoldai-research/WorldScape-Policy-2-5` (HF) | 2026-11-24 | Model card, file list |
| `manifoldai-research/WorldScape-R2SI` (HF) | 2026-10-23 | Model card, release notes |
| `EmbodiedCity/Worldscape-MoE.code` | `9ae3b8a898460c4a488d7568c7711fb0b95cabed` | README |
| `EmbodiedCity/HandWorldBench.code` | `1b56b008659da77838783436f0c77dde860de8e7` | README |
| `tsinghua-fib-lab/WorldArena` | `2da2ae253b8637ba9de3afc7bea4e087f778ee4d` | README, tree, metadata |
| RoboDojo leaderboard bundle | `index-D1o4ttdg.js`, 505,257 B, sha256 `7fbb039c…` | Changelog, leaderboard arrays, findings set |
| WorldScore leaderboard CSV | 6,598 B, sha256 `a1c51fa9…` | All 35 rows, dates, scores |
| WorldArena HF Space | `WorldArena/WorldArena` | Result JSONs, `app.py`, `data_loader.py` |
| Manifold AI official site | `www.manifoldai.cn` | Entity name, ICP, minimal copy |
| Funding coverage | Sina Finance 2026-06-18; NetEase 2026-01-14; Caixin 2026-06-18 | Facts and claims (grade B) |

Exclusions: the unrelated biomedical `manifold.ai`; vendor firmware; any private
plan; any model or dataset download; any browser rendering of the RoboDojo SPA
(the bundle was parsed directly, as in the 2026-11-27 Mibot-RUA report).

## 05. Literature Review

### 5.1 WorldScape Policy 2.0 (arXiv:2607.18840v3)

**Problem.** World Action Models (WAMs) jointly learn visual state change and
robot action, but the paper argues existing WAMs have short temporal context,
coarse episode-level language supervision, mostly text-only conditioning, and
limited visual reasoning/transfer.

**Mechanism.** WSP 2.0 has two memory paths:

- a **causal short-term visual memory** that feeds recent observations as DiT
  prefill (up to four recent chunks);
- a **long-term event memory** that organises VLM outputs into global-history,
  local-active and event-boundary representations and retrieves them in a
  progress-aware way (eight history chunks by default).

The VLM branch is a Qwen3-VL-4B model that consumes a 320×160 head-view image and
emits four planning tokens; a "semantic forcing" objective transfers event-caption
semantics into the latent planning path. The action branch is a 5B Wan2.2-5B video
DiT with a shared backbone and per-embodiment action encoders/decoders; the
action is a 20-D dual-arm vector (3-D delta position, 6-D rotation, 1-D gripper per
arm) trained with flow matching in raw action space. Three camera views are
concatenated into one canvas. (A.)

**Data.** ManipEvent-5M is the substantive contribution: 4.89 M event segments,
744.43 K episodes, 512.14 M frames, 4,982.81 hours. The table is worth reading in
full because it exposes the data strategy:

| Source | Type | Hours | Episodes (K) | Segments (M) | Training weight |
|---|---|---:|---:|---:|---:|
| Self-collected PiPER | real robot | 506.60 | 35.82 | 0.56 | **45.0%** |
| AgiBot World | public real | 2,644.08 | 160.15 | 1.16 | 32.53% |
| RoboMIND | public real | 60.75 | 10.27 | – | 0.75% |
| RoboCOIN | public real | 302.94 | 44.27 | – | 3.65% |
| DROID | public real | 500.82 | 92.23 | – | 3.07% |
| Self-collected UMI | robot-free | 90.60 | 26.02 | 0.06 | 8.0% |
| RoboTwin 2.0 | simulation | 42.16 | 35.73 | 0.145 | 3.94% |
| LIBERO | simulation | 3.86 | 1.71 | 0.005 | 0.06% |
| EgoDex | ego human | 831.00 | 338.23 | 2.96 | 3.0% |

The self-collected PiPER data is only 10.2% of the hours but 45% of the training
mix; EgoDex contributes 61% of the segments but only 3% of training. This is
deliberate upsampling of the target embodiment, not a neutral data mixture. (A.)

**Event pipeline.** The paper describes boundary detection from normalised
velocity/gripper state, semantic relabelling with an open-vocabulary VLM,
hierarchical frame sampling (episode-level up to 16 representative timestamps for
a retrospective task description; event-level up to 12 timestamps for a
single-action caption), embodied prompt
constraints (end effector, target object, initial/final state, contact mode,
failure/recovery), and multi-view conflict resolution with a
LEFT_GRIPPER→RIGHT_GRIPPER→HEAD priority. Qwen3-VL-32B is the annotation model.
(A.)

**Results.** RoboTwin 2.0, 50 tasks, 100 trials per task, clean+randomised training:

| Method | Clean | Randomised | Average |
|---|---:|---:|---:|
| WorldScape Policy 2.0 | 94.3 | 94.2 | **94.3** |
| Abot-M0.5 | 94.0 | 94.2 | 94.1 |
| LingBot-VA 2.0 | 93.8 | 93.4 | 93.6 |
| LingBot-VA | 92.9 | 91.6 | 92.3 |
| HoloBrain-0-QW | 91.9 | 92.3 | 92.1 |
| Fast-WAM | 91.9 | 91.8 | 91.9 |
| π0.5 | 82.7 | 76.8 | 79.8 |
| π0 | 65.9 | 58.4 | 62.2 |

The clean-to-randomised (C2R) setting, training on clean data only, is the more
interesting generalisation result: WSP 2.0 averages 63.3%, which the paper says is
31.9, 4.9 and 23.4 points above π0, π0.5 and Fast-WAM respectively. (A for the
paper's numbers.)

Real-robot evaluation is on a **dual-arm PiPER** platform, 20 trials per task:

| Task | Prompt | π0.5 | DreamZero | WSP 2.0 |
|---|---|---:|---:|---:|
| Folding clothes | global instruction | 60 | 45 | 75 |
| Folding box | global instruction | 65 | 55 | 75 |
| Shell game | video demo | 30 | 50 | 75 |
| Stacking blocks | goal image | 10 | 20 | 60 |
| Stacking blocks | video demo | 20 | 20 | 70 |
| Clean table (sequence) | subtask captions | 70 | 60 | 80 |

Fine-grained table cleaning: in-domain 86.7%, out-of-domain 60.0%, overall 73.3%,
versus π0.5 63.3% and DreamZero 51.7%. Ablations add short-term memory (+7.4 avg
over no memory), long-term memory (+0.7 more), and the full LSR/semantic-forcing
recipe (63.31 C2R average); the staged-training ablation goes 51.72 (scratch) →
59.62 (stage 1) → 62.43 (stages 1–2) → 63.31 (full). (A for the claims.)

**Limitations.** The paper has **no dedicated limitations section** and no
failure-mode, safety, scalability or compute discussion. It does not report GPU
count, total compute or wall-clock training time. The real-robot tasks are five
tabletop tasks on one dual-arm platform; there is no single-arm result, no
dexterous-hand result, no mobile result and no external reproduction. The paper
is a preprint with an arXiv non-exclusive licence, not a peer-reviewed artifact.
(A for the absence of those sections; C for the implied scope limits.)

### 5.2 Worldscape-MoE (arXiv:2607.03964v1)

A 5B video world model built on Wan2.2 that unifies camera trajectories, dual-arm
robot actions, dense action maps and LIBERO single-arm actions in one backbone. The
mechanism is modality-aware control injection with a shared feed-forward expert and
modality-specific experts, plus progressive MoE tuning so new action interfaces can
be added without retraining from scratch. The abstract claims that heterogeneous
supervision improves individual control abilities, gains on WorldArena and on
locomotion/hand metrics, out-of-distribution generalisation, and scaling with more
control data/experts. (A for the abstract; no numerical tables were read.)

The repository is Apache-2.0, ships code and a **partial** dataset (5,000 samples
per modality, camera samples from RealEstate10K), and says the trained weights
"will be open-sourced soon". Training scripts assume 8 GPUs, with a 64-GPU
multi-node variant; the README reports about a 50% per-step speedup from
precomputed VAE latents on H20 GPUs. This is the most reproducible world-model
artifact in the family, but it is still a research-scale training stack. (A.)

### 5.3 WorldArena and WorldArena 2.0

WorldArena (arXiv:2602.08971v2) is a benchmark for embodied world models with two
axes: video-perception quality (16 metrics across six sub-dimensions) and embodied
task functionality (world model as data engine, policy evaluator and action
planner), aggregated into EWMScore. It evaluates 14 representative models on a
curated RoboTwin 2.0 Clean-50 subset and reports a "significant
perception-functionality gap": high visual quality does not guarantee downstream
utility. The code repository has 274 stars; no license is shown in the inspected
metadata; the test set and leaderboard are on Hugging Face. (A.)

WorldArena 2.0 (arXiv:2605.17912v2) extends the benchmark along modality
(visuo-tactile), functionality (world models as online RL environments) and
platform (RoboTwin 2.0, LIBERO and a real AgileX ALOHA robot). The project site
shows RoboScape in the online-RL table, but the abstract does not name WorldScape
and the original paper text does not mention it. The benchmark is relevant as
evaluation methodology; it is not evidence for a specific policy's capability.
(A for the design; C for any Manifold-specific ranking claim.)

### 5.4 HandWorldBench (arXiv:2611.24731v2)

A hand-centric world-model benchmark from Manifold AI-affiliated authors (the
`EmbodiedCity` organisation; Wei Wu is a co-author) with Tsinghua, Zhongguancun
Academy, Tianjin University, Zhejiang University and USTC. It curates 20,500
egocentric clips from more than 600 hours, selects 500 evaluation clips across
seven task families and 22 manipulation sub-categories, and evaluates 11 models on
17 metrics across six dimensions (visual quality, hand fidelity, appearance
consistency, instruction following, physical consistency, temporal coherence).
The abstract confirms 20,500 clips, 500 evaluation clips, seven task families and
eleven models (A). Human validation is reported as 153 participants and 20,244
preference judgments with a model-ranking Spearman correlation of 0.964 (B; those
counts were not in the fetched portion). The finding is that stronger hand-pose
control does not reliably produce coherent object-state change or cross-embodiment
transfer; several hand-specific models underperform general video generators on
dexterous-hand tasks. Code is MIT; both datasets are CC BY-NC 4.0; some baseline
weights are gated or non-commercial. (A for the release terms and abstract.)

This is a well-executed benchmark release, but it is hand-centric and
non-commercial. JCHENG's PiPER X has a parallel gripper, not a dexterous hand, so
the direct applicability is low; the transferable part is the evaluation design and
the honesty about weak physical consistency.

### 5.5 RoboScape

`RoboScape: physics-informed embodied world model` (arXiv:2506.23135, Shang et al.,
2025) is the earlier world-model line cited by WorldArena. It is not the same
artifact as WorldScape, and it appears in WorldArena 2.0's online-RL table as a
baseline. It is useful for lineage (the group has been building physics-informed
world models since 2025), not as a released policy. (B, cited-in-paper.)

### 5.6 What the literature does and does not establish

The papers establish a coherent technical direction: world-model pretraining,
event-level language supervision, memory for long-horizon manipulation, and
cross-embodiment action adapters. They do **not** establish that the policy is
robust outside the five dual-arm tabletop tasks, that the world model is a
general-purpose simulator, or that the released checkpoints transfer to a
single-arm 6-DoF platform. The strongest internal evidence is the C2R ablation and
the memory/stage ablations; the weakest is the real-robot sample size (20 trials
per task, one platform) and the absence of an external reproduction. (A/C.)

## 06. Repository Investigation

### 6.1 `manifoldai-research/WorldScape-Policy`

- **Identity**: `a954cda2c619d432946e7ab533633b514f428366`; created 2026-07-16,
  last push 2026-11-16; 76 stars, 2 forks, 0 open issues; Apache-2.0; about 394 MB
  (most of it vendored RoboTwin assets under `third_party/`).
- **Structure**: `src/worldscape_policy/` (checkpoint, CLI, conditioning, data,
  memory, rollout, training, WAM/Wan2.2), `configs/`, `docs/`, `evals/`
  (`agilex`, `common`, `libero`, `robotwin2`), `experiments/robotwin/`, `recipes/`,
  `tests/` (about 40 unit-test files), `third_party/RoboTwin/`.
- **Real code, not a README-only release**: training (`training/trainer.py`,
  `runtime.py`, `objective.py`), inference (`policy.py`, `cli/serve.py`,
  `rollout/runner.py`), model (`wam/wan22/model.py`, `vae.py`,
  `flow_matching.py`), data adapters, checkpoint loading and evaluation harnesses.
- **No CI**: there is no `.github/` directory (the contents API returns 404), so
  the tests are not enforced by a workflow. This is a quality gap relative to the
  JCHENG repos, which run a gate and a test suite.
- **Dependencies**: Python 3.11, PyTorch 2.8.0, CUDA 12.9, TorchVision 0.23.0,
  DeepSpeed 0.18.9; FlashAttention optional with SDPA fallback; RoboTwin2 and the
  `manifold_msg` SDK installed separately. The validated stack is documented; the
  actual GPU model and memory are not.
- **Checkpoints**: WSP2-Pretrain 25.8 GB; WSP2-RoboTwin2-C2R-Auto 35.4 GB;
  WSP-RoboTwin2-C2R 25.8 GB; WSP-RoboTwin2-Full 25.8 GB; all on Hugging Face under
  Apache-2.0. The model card `wsp_2_pretrain` says internal paths and private
  package references were removed from public metadata; the post-trained RoboTwin
  card claims 94.3/94.2/94.3.
- **No data**: the README says users must supply HDF5 episodes or LeRobot v2
  datasets; no ManipEvent-5M download, no self-collected PiPER data.
- **Deployment**: README advises read-only HDF5 replay first, then
  `AGILEX_TRANSPORT=manifold` for live deployment; RoboTwin evaluation uses 14-D
  absolute joint actions, a 24- or 48-step horizon and nine rolling frames.
- **Maintenance**: bursty. A cluster of README edits in September 2026, functional
  training/inference work and a merged PR in October, one README change in
  November. Light but genuine maintenance; no release tags.

### 6.2 Hugging Face checkpoints

| Model | Last modified | Licence | What it is | Limits |
|---|---|---|---|---|
| `WorldScape-Policy-2` | 2026-10-20 | Apache-2.0 | 2.0 pretrain + RoboTwin post-train (25.8–35.4 GB) | 20-D dual-arm; no PiPER X single-arm card |
| `WorldScape-Policy-2-5` | 2026-11-24 | Apache-2.0 | 2.5-Preview post-trained for RoboDojo | `arx_x5` absolute joint control; RoboDojo-specific |
| `WorldScape-R2SI` | 2026-10-23 | Apache-2.0 | WSP 2 Flash/Memory checkpoints for RoboDojo | `arx_x5`; inference-only; release notes say no benchmark success rate is claimed and the training commit/seed/snapshot are not recorded |

The R2SI release notes are unusually candid: "No benchmark success rate is claimed
by this package", "successful model loading does not establish simulator task
success or real-robot suitability", and the original training commit, dataset
snapshot, seed and full command are not recorded. That is a good provenance
practice and a reminder that the leaderboard result belongs to the submission, not
to the checkpoint alone. (A.)

### 6.3 `EmbodiedCity/Worldscape-MoE.code`

Apache-2.0; 5B Wan2.2-based world model; code for camera, dual-arm, LIBERO and
dense action-map control; partial dataset (5,000 samples per modality); weights
"coming soon"; 8-GPU and 64-GPU training paths; optional VAE-latent precompute.
This is a serious research release, but training it is outside a single 3060 and
outside JCHENG's current data scale. (A.)

### 6.4 `EmbodiedCity/HandWorldBench.code`

MIT code; 17-metric evaluator; 500-case benchmark (8.7 GB) and 20,000-clip corpus
(119 GB) on Hugging Face under CC BY-NC 4.0; baseline weights separate and some
gated/non-commercial; MANO licensed separately and not included. The data pipeline
is fully described. The non-commercial data licence is a real constraint if JCHENG
ever wanted to train on it. (A.)

### 6.5 `tsinghua-fib-lab/WorldArena`

274 stars, 138 commits, 16 open issues; `video_quality/` and `embodied_task/`
code; no raw dataset in the repo (uses a RoboTwin 2.0 Clean-50 subset; test set on
Hugging Face); no license shown in the inspected metadata. The leaderboard Space
(`WorldArena/WorldArena`) contains per-model result JSONs and a Gradio app that
computes EWMScore as the mean of the 15 basic metrics after scaling 0–1 values to
0–100. The paper defines 16 metrics; the Space's `BASIC_METRICS` omits the paper's
Action Following metric, so the displayed EWMScore is a 15-metric average. The
Space has a `worldarena-results/WorldScape v0.2.json` (15 metrics,
`"open_source": "no"`) and a policy-evaluator result of 0.9953. (A for the files;
C for any rank computed outside the official app.)

### 6.6 `manifoldai-research/R2SI`

Apache-2.0 agent framework: an inner agent selects generic skills or WorldScape
Flash/Memory policies; an outer loop reflects, validates and activates versions;
the shared harness connects skills, memory, WAM policies and the agent adapter.
The repo is a thin release over the XPolicyLab adapter; weights are on Hugging
Face. No benchmark result is claimed in the README. This is an **agent harness**,
not a policy architecture; its RoboDojo agent-track score must not be read as a
model capability. (A.)

### 6.7 Engineering quality summary

Strengths: real training/inference code, Apache-2.0, open checkpoints, documented
stack, explicit action-space and embodiment abstractions, tests, honest release
notes on the R2SI checkpoint, and a clean separation between policy, data and
benchmark artifacts. Weaknesses: no CI, no dataset release, no single-arm
checkpoint, no compute reporting, no limitations section, no external
reproduction, a 25.8 GB checkpoint that assumes a datacentre GPU, and a
world-model artifact that is not publicly downloadable.

## 07. Comparative Analysis

### 7.1 Policy comparisons are benchmark-specific

The paper's RoboTwin 2.0 table and the RoboDojo-Sim board answer different
questions. RoboTwin is 50 scripted tasks with clean/randomised variants; RoboDojo
is 42 simulation tasks across generalization, precision, long-horizon, memory and
open-vocabulary dimensions, with a hidden-layout verification regime. WSP 2.0's
94.3% RoboTwin average and the 2.5-Preview's 36.05% RoboDojo-Sim success rate are
not contradictory: the second benchmark is harder and broader. They are also not directly comparable
to a JCHENG fixed-cell task. (A for the numbers; C for the comparison.)

| Method | RoboTwin 2.0 avg | RoboDojo-Sim avg / SR | Notes |
|---|---:|---:|---|
| WorldScape Policy 2.0 | 94.3 | – | self-reported, 50 tasks |
| WorldScape Policy 2.5-Preview | – | 42.45 / 36.05% | WAM entry; leads WAM/VLA on SR, trails WALL-OSS on avg |
| WALL-OSS-1.0-lite | – | 42.59 / 34.97% | VLA entry; higher avg than WSP |
| VPP2 | – | 39.26 / 32.26% | VLA entry |
| LingBot-VA 2.0 | 93.6 | – | paper baseline |
| Abot-M0.5 | 94.1 | – | paper baseline |
| π0.5 | 79.8 | – | paper baseline |
| WorldScape-R²SI | – | 46.58 / 39.35% | agent + WAM, not a pure policy |

The R2SI row is the most easily misread: it is an agent that can call WSP
Flash/Memory policies, not a standalone policy. The RoboDojo bundle does not list
it in the findings/asterisk set, but the agent track allows external tools and
memory; its score is not a WAM score. (A for the bundle data; C for the
interpretation.)

### 7.2 Data strategy comparison

| Dimension | Manifold AI | JCHENG |
|---|---|---|
| Own-real data | 506.6 h, 35.82 K episodes on dual-arm PiPER | tens of episodes on single-arm PiPER X |
| Action space | 20-D dual-arm | 7-D single-arm |
| Annotation | event boundaries + hierarchical captions + goal images + video demos | episode-level task labels, commanded/measured split |
| Training mix | 45% self-collected PiPER, 32.5% AgiBot, 8% UMI, 3% EgoDex | no large-scale pretraining; offline harness only |
| Compute | 5B video DiT + 4B VLM; no GPU count reported | RTX 3060 laptop; Pi 5 is not a training host |

The lesson is not "collect 500 hours"; it is "segment, caption and upweight the
target embodiment". JCHENG can adopt the event-segmentation and caption schema at
its current scale, but it cannot reproduce the pretraining recipe. (A for the
table; C for the recommendation.)

### 7.3 Openness comparison

| Artifact | Code | Weights | Data | Licence |
|---|---|---|---|---|
| WSP 2.0 policy | Yes | Yes (Apache-2.0) | No (ManipEvent-5M not released) | Apache-2.0 code/weights |
| Worldscape-MoE | Yes | "Soon" | Partial (5k/modality) | Apache-2.0 code; data/weights separate |
| HandWorldBench | Yes | Baselines separate/gated | Yes (CC BY-NC 4.0) | MIT code, non-commercial data |
| WorldArena | Yes | N/A | Test set on HF; no raw dataset in repo | No licence shown |
| WorldScape world model | Not found | Not found | Not found | Unknown |

The WorldScore CSV labels the WorldScape entries "Open Source" and links
`worldscape.io`; that host returns "Not found" (the certificate is for
`robocap.worldscape.io`, which also returns "Not found"), and no WorldScape world
model repository or checkpoint was found in the `manifoldai-research` organisation
or GitHub search. The WorldArena result file for WorldScape v0.2 says
`"open_source": "no"`. The label is therefore inconsistent, and "open-source world
model" is not supported by the artifacts inspected. (A for the dead link and the
metadata; C for the inference.)

### 7.4 Simpler alternatives

For JCHENG's actual next step, a behaviour-cloning or small VLA baseline trained on
its own 7-D episodes is simpler, cheaper and directly evaluable on the fixed cell.
WSP 2.0 is useful as a reference architecture and as a source of data-engineering
ideas, not as a shortcut around collecting and labelling JCHENG data. A
world-model evaluator (WorldArena-style) is a later option, not a prerequisite.
(C.)

## 08. Critical Findings

### 8.1 Claim audit

| Claim | Evidence | Grade | Verdict |
|---|---|---|---|
| "WorldScape ranks #1 on WorldArena" | WorldArena Space: policy-evaluator 99.53 (rank 1/19); overall EWMScore ~68.3 (rank ~44/127 in our recomputation) | A / C | Holds in the current snapshot only for the policy-evaluator sub-track; not an overall world-model rank |
| "WorldScape ranks #1 on WorldScore, held for nearly two months, with ~10% of competitors' parameters" | CSV: WorldScape-0.1/0.2/0.2(MoE) were #1 Static/Dynamic when added; latest #1 Dynamic (76.23), #2 Static (85.13 vs 85.53) | A / C | Rank claim supported at entry dates; "10% parameters" not in the CSV and not independently verified; the leaderboard is self-sampled/self-evaluated |
| "WorldScape Policy beats VLA models" | RoboTwin 94.3 vs π0.5 79.8, LingBot-VA 2.0 93.6; RoboDojo-Sim 36.05% SR vs WALL-OSS 34.97% | A | Supported on the paper's and RoboDojo's benchmarks; not a universal claim |
| "First to validate in-context learning" | Paper demonstrates goal-image/video conditioning and one-shot transfer; ICL is a broad prior research area | B | Marketing framing; the paper shows multimodal conditioning, not a first-in-field result |
| "WorldScape is open source" | WorldScore CSV says "Open Source"; WorldArena JSON says `open_source: "no"`; `worldscape.io` dead; no world-model weights found | A | Not supported; do not repeat |
| "ManipEvent-5M is available" | No download in the paper, project page or repo; README tells users to bring their own data | A | False as of 2026-11-30 |
| "WSP 2.5 / R2SI checkpoints are PiPER X policies" | Model cards: `arx_x5` absolute joint control; RoboDojo post-training | A | False; they are ARX X5 / RoboDojo checkpoints |

**The "nearly two months" detail is metric-specific.** The WorldScore CSV shows
the dynamic score was #1 from 2026-04-08 (WorldScape-0.1, 73.18) until 2026-06-03
(EvoPhys-World, 73.78), about 56 days; the static score was #1 from 2026-04-08
until 2026-04-30 (EonWorld, 81.08), about 22 days. The claim is accurate for the
dynamic metric, not for both. (A for the CSV; C for the day count.)

### 8.2 The benchmark gap is the finding

The same family reports 94.3% on RoboTwin 2.0 and 36.05% on RoboDojo-Sim. That is
not evidence of a bug; it is evidence that "SOTA" is benchmark-relative. For
JCHENG, the useful question is not "which leaderboard is first" but "what does the
policy do on the fixed cell, with the cell's objects, lighting, camera and
clearance". No leaderboard answers that. (A/C.)

### 8.3 WorldArena's "#1" is a sub-track

This is a snapshot statement: an earlier leaderboard could have ranked a version
first overall, but the current Space does not. The Space contains per-model JSON
files. WorldScape v0.2's policy-evaluator score is 0.9953, the highest of the 19
policy-evaluator files we read. Its 15 basic metrics average about 68.3 on the
same 0–100 scale used by the Space's `data_loader.py`; our recomputation over 127
result files with at least 10 metrics places it around rank 44. The official leaderboard may apply
filters or display a different default metric, so the rank is approximate, but the
gap between "99.53 policy evaluator" and "~68 overall" is large enough that the
claim must name the track. (A for the JSON; C for the rank.)

### 8.4 The data is the moat, and it is closed

ManipEvent-5M's value is not the raw hours (AgiBot and EgoDex dominate the hours);
it is the event decomposition and the deliberate 45% upweighting of self-collected
PiPER data. That is exactly the part that is not released. The paper gives enough
method detail to reimplement a smaller version, which is the realistic path for
JCHENG. (A for the table and pipeline; C for the reimplementation path.)

### 8.5 Release hygiene is mixed

Positive: Apache-2.0 code and weights, model cards, checkpoint manifests, a
release-notes file that explicitly disclaims benchmark success, and a real test
suite. Negative: no CI, no dataset, no compute reporting, no limitations section,
and inference-only checkpoints whose training commit/seed/snapshot are not
recorded. The R2SI notes are a model of honesty about provenance; the paper's
absence of a limitations section is the opposite. (A.)

### 8.6 What would change the conclusion

- A released single-arm PiPER X checkpoint or a documented adapter recipe with a
  reproducible evaluation.
- A ManipEvent-5M release (or a documented subset) with licence terms.
- An independent reproduction of the RoboTwin or RoboDojo result, including
  seeds and hidden-layout checks.
- A public WorldScape world-model checkpoint with a clear licence.
- A JCHENG fixed-cell evaluation showing the policy's success rate and failure
  modes on the actual objects and camera.

Without one of these, the correct classification is "credible research reference,
not a deployable component". (C.)

## 09. Engineering Applicability

### 9.1 Fit matrix

| Dimension | Fit | Reason |
|---|---|---|
| Architecture | Partial | WSP 2.0 is a policy proposal engine; it can sit behind a policy server and emit intents, but it is not a ROS 2 node and has no lease/stop-latch integration |
| Embodiment | Poor | 20-D dual-arm checkpoints; JCHENG is 7-D single-arm; 2.5/R2SI are ARX X5; no PiPER X single-arm checkpoint |
| Compute | Poor | 25.8 GB checkpoint, 5B DiT + 4B VLM; an RTX 3060 (6–12 GB) cannot hold it in full precision; the Pi 5 is not a candidate |
| Data | Poor at pretraining scale, good at pipeline level | 506.6 h self-collected PiPER vs tens of episodes; event segmentation/captioning is transferable |
| Safety boundary | Good if integrated correctly | The policy can only propose; `jcheng-system` keeps `ExecuteMotion`, lease, deadman, limits and stop latch |
| Licence | Mixed | Code/weights Apache-2.0; training data includes public datasets with their own terms; HandWorldBench data is CC BY-NC 4.0 |
| Maintenance | Medium | No CI, light maintenance, inference-only checkpoints, no release tags; a JCHENG dependency would need a pinned fork and its own tests |

### 9.2 Compute estimate

The checkpoint is 25.8 GB; at bf16 the 5B video DiT is about 10 GB and the 4B
VLM about 8 GB, roughly 18 GB of weights before activations and the action
expert. A 24 GB card is
tight; a 48–80 GB datacentre GPU is the realistic inference target. The repository
does not document a minimum GPU, latency or throughput, so any JCHENG estimate is
an inference, not a measurement. (C.)

### 9.3 Integration path, if pursued

1. Run WSP 2.0 **offline** on a rented GPU: load the pretrain checkpoint, replay a
   recorded JCHENG episode, and check the action shape and latency.
2. Implement a **7-D single-arm adapter** in a fork; do not modify the upstream
   model or copy vendor code into `jcheng-system`.
3. Expose the policy as an operator-side server (HTTP/WS or a domain-42 intent
   publisher) that emits bounded proposals; the system layer validates and
   executes.
4. Add a JCHENG benchmark suite with fixed-cell tasks, measured state, multiple
   seeds and a failure taxonomy; compare against a behaviour-cloning baseline.
5. Keep the current teach-replay path as the rollback.

Steps 1–5 are a design, not an execution. Any motion step still requires the
normal per-session operator authorization and must not be triggered by CI or an
unattended run.

### 9.4 Cost, risk and rollback

Integration cost is dominated by the 7-D adapter, the policy server, the GPU and
the evaluation set, not by the model download. The main risks are (a) spending GPU
time on a checkpoint that cannot transfer, (b) importing a dual-arm action
convention into a single-arm cell, (c) treating a leaderboard score as a JCHENG
acceptance result, and (d) licence ambiguity in the training data. The rollback is
simple: the current fixed-cell teach-replay path remains the production path; the
WSP work stays offline until it beats the baseline on the cell's own tasks. (C.)

## 10. Recommended Approach

**Recommended: reference adoption, not deployment.**

1. **Adopt the data pipeline.** Implement event segmentation (normalised
   velocity/gripper boundary detection), hierarchical captions (episode-level task
   description; event-level single-action caption with end effector, target
   object, initial/final state, contact mode, failure/recovery), and a
   multi-view conflict rule. Run it on JCHENG's existing PiPER X episodes and
   measure label consistency and coverage before changing any training.
2. **Treat WSP 2.0 as an open-weight reference.** Read the code and the
   embodiment/action-space abstractions; do not fork it into a runtime dependency.
   If a GPU experiment is funded, load the pretrain checkpoint and test a 7-D
   adapter offline, with no robot motion.
3. **Adopt benchmark discipline, not scores.** Report the track (WAM vs agent),
   the metric (average vs success rate), the seed count, the hidden-layout check
   and the artifact release. The RoboDojo and WorldArena protocols are useful
   templates; their numbers are not JCHENG acceptance criteria.
4. **Watch four releases.** ManipEvent-5M, a single-arm/PiPER X checkpoint, a
   public WorldScape world-model checkpoint, and a licence clarification for the
   training data. Any one of them changes the cost/benefit.

**Alternatives.**

- **Behaviour-cloning / small VLA baseline on JCHENG data.** Simpler, cheaper, and
  directly evaluable on the fixed cell. This is the right default until a
  pretrained checkpoint shows transfer.
- **World-model-as-evaluator.** Use a world model to score candidate policies
  offline, not to generate actions on the robot. This is a later experiment and
  requires a validated simulator.
- **Wait for the dataset.** If ManipEvent-5M is released with a usable licence,
  re-evaluate the data recipe; the policy architecture is already open.

**Rejected.**

- Direct deployment of WSP 2.0/2.5/R2SI on the PiPER X cell. The action space,
  embodiment, compute and safety integration do not fit.
- Running a 25.8 GB checkpoint on the RTX 3060 laptop or the Pi 5.
- Calling WorldScape "open source" or citing its WorldArena sub-score as an
  overall world-model rank.
- Using the RoboDojo agent-track R2SI score as evidence of a WAM capability.
- Using RoboTwin 94.3% as evidence that the policy will work on JCHENG objects.

## 11. Experimental Design

All experiments below are **designed, not run**. No model was loaded, no dataset
was downloaded, and no robot motion was performed.

### MVE-0 — Event segmentation and hierarchical captions on JCHENG episodes

- **Hypothesis**: an event-level segmentation and caption schema, applied to
  JCHENG's PiPER X episodes, produces more consistent training labels than the
  current episode-level task label, at a cost that fits an offline laptop/GPU run.
- **Baseline**: current episode-level labels and fixed-window chunks.
- **Independent variable**: event segmentation + hierarchical captions.
- **Controlled variables**: same episodes, same camera views, same train/val
  split, same label budget.
- **Environment**: offline; `jcheng-learning` dataset contract; no ROS, no device.
- **Metrics**: boundary agreement with a human annotator (IoU / ±1 frame),
  caption correctness on a sampled audit, label coverage (episodes with at least
  one valid event), annotation time per episode, and inter-annotator agreement.
- **Acceptance**: ≥80% boundary agreement on the audit sample; ≥90% caption
  correctness; coverage ≥95% of episodes; no change to the dataset contract.
- **Failure**: <60% boundary agreement or <75% caption correctness; stop and
  keep the episode-level labels.
- **Logging**: episode IDs, segment boundaries, captions, annotator, prompt
  version, model version, timestamps; store under `experiments/20261130-.../`.
- **Rollback**: no production change; the pipeline is a separate tool.

### MVE-1 — WSP 2.0 checkpoint load and 7-D adapter feasibility

- **Hypothesis**: the WSP 2.0 pretrain checkpoint can be loaded on a rented
  GPU and a 7-D single-arm adapter can be instantiated without retraining the
  backbone.
- **Baseline**: the released checkpoint's documented 20-D dual-arm path.
- **Independent variable**: a 7-D adapter configuration.
- **Controlled variables**: checkpoint revision, dtype, batch size 1, same
  inference script.
- **Environment**: rented 48–80 GB GPU; offline replay of one JCHENG episode;
  no robot.
- **Metrics**: load success, peak VRAM, load time, end-to-end latency for one
  chunk, action shape/dtype, and whether the adapter preserves the checkpoint's
  normalisation metadata.
- **Acceptance**: checkpoint loads without modification; peak VRAM < 80 GB;
  one 24-step chunk in < 1 s (target; not a hard requirement); action shape
  matches the 7-D profile.
- **Failure**: OOM at 80 GB, adapter shape mismatch that requires backbone
  surgery, or missing normalisation metadata.
- **Logging**: GPU model, driver, CUDA, PyTorch, checkpoint SHA, config, peak
  VRAM, latency, error trace.
- **Rollback**: delete the rented instance; no repository change beyond a
  checked-in experiment note.

### MVE-2 — Small adapter/LoRA fine-tune versus behaviour cloning

- **Hypothesis**: a small adapter/LoRA fine-tune of WSP 2.0 on JCHENG's own
  episodes beats a behaviour-cloning baseline on a held-out fixed-cell task.
- **Baseline**: behaviour cloning on the same data, same action space.
- **Independent variable**: WSP 2.0 pretrain + adapter/LoRA.
- **Controlled variables**: data split, camera, action normalisation, evaluation
  protocol, seeds.
- **Environment**: rented GPU for training; offline evaluation or a simulation
  plant first; real-robot evaluation only with per-session operator authorization.
- **Metrics**: held-out action error (rad, m), task success rate over N trials,
  intervention count, and failure taxonomy.
- **Acceptance**: success rate at least 10 points above the baseline with
  non-overlapping confidence intervals over three seeds.
- **Failure**: no improvement, or improvement only on the training objects.
- **Logging**: seeds, configs, checkpoint hashes, per-trial videos (outside git),
  failure labels.
- **Rollback**: keep the behaviour-cloning baseline as the production candidate.

## 12. Limitations & Uncertainties

- **No model run.** All performance statements are the authors' or the
  leaderboards'; nothing was reproduced on JCHENG hardware. The hardware-fit
  estimates are inferences from checkpoint size, not measurements.
- **Hugging Face direct access failed** from this host (`huggingface.co` refused
  connections); metadata and model cards were read through `hf-mirror.com`. The
  mirror is not the canonical service, and a file list is not a download test.
- **WorldArena rank is approximate.** The Space computes EWMScore in its own app;
  our recomputation uses the 15 basic metrics and the app's 0–1 scaling rule, but
  may differ from the official filtered view. The policy-evaluator rank (1/19) is
  from the result files, not from a rendered leaderboard.
- **WorldScore is self-sampled/self-evaluated.** The CSV rows for WorldScape say
  "Sampled by: WorldScape Team; Evaluated by: WorldScape Team"; the entries are
  not independent evaluations. The "Open Source" label is contradicted by the
  WorldArena JSON and by the dead `worldscape.io` link.
- **Company facts are media-sourced.** Founding date, funding rounds, investor
  list and CEO background come from Sina Finance, NetEase and Caixin, not from a
  company disclosure or a registry filing. The Tsinghua FIB lab origin appears in
  funding summaries but was not confirmed by the official site; treat it as B/C.
- **No dataset access.** ManipEvent-5M's composition and pipeline are described in
  the paper, but the data itself was not available; the paper's data table is the
  only evidence for the mixture.
- **No legal review.** Apache-2.0 is permissive for code and weights, but the
  training data includes AgiBot World, DROID, EgoDex and other public datasets
  with their own terms; a commercial-use review is out of scope here.
- **No independent benchmark audit.** RoboDojo is committee-run and the bundle is
  authoritative for what the site publishes, but we did not run the benchmark or
  verify the submissions' artifacts; WorldArena's 274-star repo has no licence
  shown and no raw dataset.
- **The name is ambiguous.** `manifold.ai` (biomedical) is a different company and
  is excluded; a reader searching "Manifold AI" may land on the wrong entity.
- **Dates are 2026.** The sources are recent and some are self-published; a
  later snapshot may change the rankings.

What would close the gaps: a GPU run of MVE-1, a released ManipEvent-5M subset, a
single-arm checkpoint, an independent RoboTwin/RoboDojo reproduction, and a
licence review of the training data.

## 13. References

1. H. Su, Z. Liu, X. Jin, H. Dou, C. Hu, B. Li, Z. Liu, R. Xu, J. Fang, X. Zhang,
   Z. Yang, X. Yang, C. Gao, J. Yan, Y. Li, W. Wu. "WorldScape Policy 2.0:
   Empowering Steerable World Action Modeling with Reasoning-Augmented Memory and
   In-Context Learning." arXiv:2607.18840v3, 2026-10-20.
   <https://arxiv.org/abs/2607.18840>
2. J. Fang, Y. Xu, Z. Wang, C. Gao, Y. Huang, Z. Wang, R. Tang, M. Jia, B. Zhao,
   W. Zhang, X. Zhang, H. Su, Y. Shang, W. Wu, X. Chen, Y. Li. "Worldscape-MoE: A
   Unified Mixture-of-Experts World Model for Scalable Heterogeneous Action
   Control." arXiv:2607.03964v1, 2026-07-04. <https://arxiv.org/abs/2607.03964>
3. Y. Shang, Z. Li, Y. Ma, W. Su, X. Jin, Z. Wang, L. Jin, X. Zhang, Y. Tang,
   H. Su, C. Gao, W. Wu, X. Liu, D. Shah, Z. Zhang, Z. Chen, J. Zhu, Y. Tian,
   T.-S. Chua, W. Zhu, Y. Li. "WorldArena: A Unified Benchmark for Evaluating
   Perception and Functional Utility of Embodied World Models." arXiv:2602.08971v2,
   2026-02-11. <https://arxiv.org/abs/2602.08971>; leaderboard
   <https://world-arena.ai>
4. Z. Li, Y. Ma, Y. Shang, L. Jin, S. Wang, J. Fang, Z. Wang, X. Liu, Y. Tang,
   X. Jin, Z. Wang, W. Su, X. Zhang, H. Su, W. He, W. Wu, H. Duan, G. Wetzstein,
   X. Liu, D. Shah, Z. Zhang, Z. Chen, J. Zhu, Y. Tian, T.-S. Chua, X. Wang,
   W. Zhu, C. Gao, Y. Li. "WorldArena 2.0: Extending Embodied World Model
   Benchmarking on Modality, Functionality and Platform." arXiv:2605.17912v2,
   2026-10-26. <https://arxiv.org/abs/2605.17912>
5. Z. Wang, J. Xu, L. Wang, S. Wang, J. Fang, Z. Wang, X. Liu, R. Tang, Y. Ma,
   X. Zhang, J. Chen, W. Wu, C. Gao, Y. Li, Z. Chen. "HandWorldBench: A Unified
   Benchmark for Hand-Centric World Models." arXiv:2611.24731v2, 2026-11-21.
   <https://arxiv.org/abs/2611.24731>
6. Y. Shang, X. Zhang, Y. Tang, L. Jin, C. Gao, W. Wu, Y. Li. "RoboScape:
   Physics-Informed Embodied World Model." arXiv:2506.23135, 2025.
   <https://arxiv.org/abs/2506.23135>
7. `manifoldai-research/WorldScape-Policy`, commit
   `a954cda2c619d432946e7ab533633b514f428366`, Apache-2.0, accessed 2026-11-30.
   <https://github.com/manifoldai-research/WorldScape-Policy>
8. `manifoldai-research/WorldScape-Policy-2`, Hugging Face model, revision
   `d2d65c3b…`, last modified 2026-10-20, Apache-2.0, accessed via mirror
   2026-11-30. <https://huggingface.co/manifoldai-research/WorldScape-Policy-2>
9. `manifoldai-research/WorldScape-Policy-2-5`, Hugging Face model, last modified
   2026-11-24, Apache-2.0, accessed via mirror 2026-11-30.
   <https://huggingface.co/manifoldai-research/WorldScape-Policy-2-5>
10. `manifoldai-research/WorldScape-R2SI`, Hugging Face model, last modified
    2026-10-23, Apache-2.0, release notes inspected via mirror 2026-11-30.
    <https://huggingface.co/manifoldai-research/WorldScape-R2SI>
11. `EmbodiedCity/Worldscape-MoE.code`, commit
    `9ae3b8a898460c4a488d7568c7711fb0b95cabed`, Apache-2.0, accessed 2026-11-30.
    <https://github.com/EmbodiedCity/Worldscape-MoE.code>
12. `EmbodiedCity/HandWorldBench.code`, commit
    `1b56b008659da77838783436f0c77dde860de8e7`, MIT code / CC BY-NC 4.0 data,
    accessed 2026-11-30. <https://github.com/EmbodiedCity/HandWorldBench.code>
13. `tsinghua-fib-lab/WorldArena`, commit
    `2da2ae253b8637ba9de3afc7bea4e087f778ee4d`, accessed 2026-11-30.
    <https://github.com/tsinghua-fib-lab/WorldArena>
14. `manifoldai-research/R2SI`, commit
    `acc271cf5dc9f80bf2edd41707beb34b602fce5f`, Apache-2.0, accessed 2026-11-30.
    <https://github.com/manifoldai-research/R2SI>
15. RoboDojo leaderboard single-page application bundle,
    `https://robodojo-benchmark.com/assets/index-D1o4ttdg.js`, 505,257 B,
    sha256 `7fbb039c5f06ec8fd5d6571fb8190d900fdd7e12dc9a0d2e2402c1791db2f32c`,
    accessed 2026-11-30. Changelog entries 2026/10/17 (WorldScape-R²SI) and
    2026/11/29 (WorldScape Policy 2.5-Preview); leaderboard arrays and findings
    set parsed directly.
16. WorldScore leaderboard CSV,
    `https://huggingface.co/spaces/Howieeeee/WorldScore_Leaderboard/raw/main/leaderboard.csv`,
    6,598 B, sha256
    `a1c51fa9e6f1d4970f58293f4f648dda890a68d987f48b21ab8e61e0542adff3`,
    accessed via mirror 2026-11-30.
17. WorldArena Hugging Face Space `WorldArena/WorldArena`, result JSONs,
    `app.py` and `src/data_loader.py`, accessed via mirror 2026-11-30.
    <https://huggingface.co/spaces/WorldArena/WorldArena>
18. WorldScape Policy project page,
    <https://manifoldai-research.github.io/WorldScape-Policy/>, accessed
    2026-11-30.
19. Manifold AI official site, <https://www.manifoldai.cn>, entity "北京流形空间
    科技有限公司", ICP 京ICP备2025128832号, accessed 2026-11-30.
20. Sina Finance, "「流形空间」再获数亿元融资，6轮融资近10亿元", 2026-06-18.
    <https://finance.sina.com.cn/wm/2026-06-18/doc-inicvvzp5342945.shtml>
21. NetEase, "流形空间完成超亿元天使+轮融资，君联资本、同创伟业领投",
    2026-01-14. <https://m.163.com/dy/article/KJ5C53VF05198R3E.html>
22. Caixin, "世界模型公司融资潮起 中国流形空间、美国 Odyssey 获大额融资",
    2026-06-18. <https://companies.caixin.com/m/2026-06-18/102455449.html>
23. JCHENG internal: `jcheng-learning/docs/m3/00-PLAN.md`,
    `jcheng-learning/docs/m1/04-DATA-CONTRACT.md`, `jcheng-learning/capability.yaml`,
    `jcheng-benchmark/README.md`, and the workspace `AGENTS.md` (accessed
    2026-11-30).

---

Evidence grades: **S** reproduced on this system · **A** direct primary source or
code · **B** credible indirect evidence · **C** inference from existing evidence ·
**D** unverified hypothesis. No S-grade claim appears in this report: nothing was
run on JCHENG hardware.
