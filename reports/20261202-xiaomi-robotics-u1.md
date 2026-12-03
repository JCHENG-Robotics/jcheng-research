# Xiaomi-Robotics-U1: a multi-view editing data engine — evidence and fit for the PiPER cell

> Report status: **draft** (draft | reviewed | superseded). Date: 2026-12-02.
> Author: ZCode. Reviewer: pending.
> Decision this informs: whether to use U1-generated multi-view edits for PiPER-cell data augmentation, defer until a smaller or independently validated variant, or reject it.
> Research boundary: no 96 GB GPU; the model was **not** run; the 50 MB technical-report PDF was not downloaded (the arXiv HTML full text was read instead); weights were not downloaded; the benchmark was not reproduced; no real-robot evaluation was performed.

## 01. Executive Summary

Xiaomi-Robotics-U1 is a real, open-weight 34B autoregressive model for embodied multi-view editing, released on 2026-12-01/02 with code, weights and a technical report under Apache-2.0. It is **not a robot policy**. It edits or generates three synchronized camera views (head and both wrists), and the headline real-robot result — out-of-distribution (OOD) success 11.1% → 82.2% — comes from post-training Xiaomi's XR-1 policy on U1-edited demonstrations (37/45 vs 5/45 OOD trials). (A)

The evidence is promising but not independent. The editing benchmark is Xiaomi's own 336-case three-view set, graded by a single VLM judge (Gemini 4 Argon); the overall 6.56 vs Nano Banana 2.1's 6.52 is a 0.04 margin, although the multi-view-consistency lead (6.54 vs 6.15) is larger. The paper does not state a held-out split, no public release of the 336 cases was found, and no human evaluation or third-party replication was found. The RoboDojo simulation result (4.4% → 16.3% over 900 random-split rollouts per policy) is three-seed and more solid, but the Clean average is flat (24.6% → 24.4%) and several tasks regress. The real-robot result is 45 OOD trials per policy: a large effect on a small sample. (A/B/C)

For JCHENG's fixed PiPER cell the fit is narrow. Scene generation requires a bimanual, three-view embodiment (ARX, AgiBot G1/G2, AgileX Aloha) and six-key bimanual proprioception; the cell has one execution arm plus a top camera and one wrist camera. Only `scene_edit` is potentially usable: it accepts 1–8 views, but every released training and benchmark row is three-view, the prompt carries no view labels, all views are resized to the first view's size, and the paper's “inference always requests High” consistency rule is not what the released prompt builder does. There is no two-view or single-arm evidence. The 34B weights are ~68 GB in bf16 and need one 96 GB GPU or two 80 GB GPUs; the local RTX 3060 6 GB and the Orin cannot host it. (A/C)

**Recommendation: defer, and do not deploy.** If data augmentation becomes a funded priority, run a two-stage offline minimum viable experiment (MVE): first a two-view PiPER edit-coherence audit, then — only if that passes — a SmolVLA augmentation comparison against the original M2 recipe and a classic photometric control. Reject local deployment, scene generation on PiPER, using U1 as a policy or runtime world model, and full fine-tuning. (C)

## 02. Research Questions

The question as asked: what is Xiaomi-Robotics-U1, and is it useful to JCHENG?

Sub-questions:

1. **What is U1?** Model class, inputs and outputs, training objective, released artifacts, license, hardware envelope. (Q1)
2. **What do its numbers measure?** The 336-case editing benchmark, the RoboDojo simulation result, and the real-robot 11.1% → 82.2% result; sample sizes, judges, seeds, splits and missing evidence. (Q2)
3. **Does it fit the fixed PiPER cell?** Two cameras (top + wrist), one execution arm, 51 own-real episodes / 25,541 frames, SmolVLA-450M on a 6 GB laptop GPU, L2 motion only through `ExecuteMotion`. (Q3)
4. **What is the smallest useful experiment, and what are the alternatives?** (Q4)

Constraints:

- **Hardware:** RTX 3060 Laptop 6 GB, AGX Orin, Pi 5; no 96 GB GPU and no multi-GPU node.
- **Safety:** any real-robot motion needs separate per-session operator authorization; U1 must stay offline and outside the L2/L3 runtime.
- **Contracts:** no DDS domain, no lease, no `ExecuteMotion`, no new cross-repo contract.
- **Evidence:** synthetic or edited data is never reported as hardware validation; a failed bound stays failed.
- **Budget:** no cloud-GPU spend was authorized for this investigation; all numbers below are desk estimates.

Deliverable: a 13-section report and a source record; a recommendation and a pre-registered MVE design, not an executed experiment.

## 03. Current System Analysis

### 3.1 The cell

The current target is the fixed PiPER cell, not the frozen ArmPi. The PiPER unit has a left PiPER X **execution** arm and a right **read-only teach** arm; the teach arm is not part of the transform tree. The cell has a top camera and a wrist camera (the wrist hand-eye is registered as `tools.wrist_camera_left`), and `cell→base_link` / `cell→top_optical` were measured on 2026-11-30. The cell documentation is `jcheng-perception/docs/CELL_FRAME.md`; the local checkout used for this report is at `c03b8a4` (a working branch, not a release pin). (A for the cell layout; A for the two-camera rig)

This is a **two-view, single-arm** setup. U1's embodied editing interface was trained and evaluated on **three-view, bimanual** triplets: head + left wrist + right wrist. That difference is the central applicability risk, not a configuration detail.

### 3.2 The offline learning path

`jcheng-learning` is an offline L3 data/training plane with `hardware_access: none`. The formal M2 configuration (`jcheng-learning/configs/m2/piper-x-own-real-v1.yaml`, local `cf03b7f`) pins:

- dataset `own-real-piper_x-20261129-000004`, 51 operator-recorded episodes / 25,541 frames at 30 fps, `state.truth=bus_read`, `truth_source=bus_read`;
- split: 50 training episodes, `ep_0050` as the temporal holdout;
- policy `lerobot/smolvla_base` (450M), batch 8, gradient accumulation 8, 1,000 optimizer updates, seed 0;
- training host: RTX 3060 Laptop 6 GB (the M2 plan explicitly keeps the Orin out of M2 training).

The data contract forbids fabricated fill, requires measured state for pose truth, and keeps datasets outside git. The M2 path is therefore a natural consumer for synthetic augmentation — but it is also a 450M-policy / 51-episode path, far from U1's 34B / multi-million-sample regime.

### 3.3 The safety boundary

The system layer is the only origin of motion. `jcheng-learning` publishes no motion; any U1 use would be an offline data-generation tool that writes images and metadata, never a runtime node. There is no DDS domain, no lease, no `ExecuteMotion`, and no new contract in this proposal. This is compatible with U1, which is an offline image model with no robot interface. (A)

### 3.4 The local hardware envelope

The workstation has an RTX 3060 Laptop 6 GB, 27 GiB RAM and no 96 GB GPU; the Orin is an inference/perception host, not a 34B training or serving host. U1's own documentation recommends one 96 GB GPU or two 80 GB GPUs, and its training guide assumes eight 80 GB+ GPUs. Local execution is therefore excluded before any quality question. (A)

## 04. Research Methodology

### 4.1 Search terms and sources

Primary terms: `Xiaomi-Robotics-U1`, `U1 multi-view editing`, `ScanAR`, `Emu3.5`, `Xiaomi-Robotics-U0`, `XR-1`, `RoboDojo`, `AgiBotWorld-Beta`, `InternData-A1`, `RoboCOIN`. Secondary terms: `embodied data augmentation`, `multi-view editing`, `world model`, `VLM judge`.

Sources read:

| Source | Version / identifier | What was read |
|---|---|---|
| Technical report | [arXiv:2612.01730v1](https://arxiv.org/abs/2612.01730), submitted 2026-12-01 13:00:30 UTC | Full HTML text (574,534 B), including Appendices A–D; the 50 MB PDF was not downloaded |
| Code repository | [XiaomiRobotics/Xiaomi-Robotics-U1](https://github.com/XiaomiRobotics/Xiaomi-Robotics-U1) @ `47cac37fb9df1d219e2dfaa6d4445a429737bd32` (2026-12-02) | README, guides, configs, prompts/processing/generation/ScanAR/serve/train code, tests, tree, commits, issues, license/NOTICE |
| Project page | <https://robotics.xiaomi.com/xiaomi-robotics-u1.html> | Full page text: overview, data pipeline, capabilities, benchmark, real-robot results, ScanAR, beta-access link |
| Model weights | HF `XiaomiRobotics/Xiaomi-Robotics-U1` and `-ScanAR` | Metadata via `hf-mirror.com`: 34,103,460,864 BF16 parameters, Apache-2.0, 15/14 safetensors shards, config `Qwen3ForCausalLM`; weights not downloaded |
| Predecessor | [Xiaomi-Robotics-U0](https://github.com/XiaomiRobotics/Xiaomi-Robotics-U0) @ `e722003980958f242203af265718ee980b834deb`; [arXiv:2607.11643](https://arxiv.org/abs/2607.11643) | README full; abstract; model list (34B, 4B, FlashAR, Sequence) |
| Downstream policy | [Xiaomi-Robotics-1](https://github.com/XiaomiRobotics/Xiaomi-Robotics-1) @ `0dd7aef8dc87296246aae812a1f59ccb708e5546`; arXiv:2607.15330 | Prior report and U1 paper description; 5B XR-1 weights used in U1's experiments |
| Benchmark context | [RoboDojo](https://github.com/RoboDojo-Benchmark/RoboDojo) @ `87c83151bcd040c9d22dfeb81873321b60e4f477` | Prior Mibot-RUA report; 42-task, five-dimension protocol; Generalization suite is 12 tasks |
| Dependencies | Emu3.5, Qwen3, vLLM 0.11.0 | Via README, NOTICE, `pyproject.toml` |

Chinese media coverage (IT之家, 财联社, 凤凰网科技, DoNews, 36Kr, 潮新闻) was used only to confirm that the release was reported (search-result summaries; the articles were not read in full); it is announcement-level, not technical validation, and was not used for any numeric claim.

### 4.2 Inclusion and exclusion

Included: primary paper, official code, official project page, model metadata, predecessor and benchmark sources. Excluded: social-media summaries as evidence; the 50 MB PDF (the HTML full text was sufficient and cheaper); model weights (68 GB); the 336-case benchmark (no public release found); any model execution (no 96 GB GPU); any real-robot trial.

### 4.3 What was not done

- No U1 inference, no fine-tuning, no ScanAR benchmark.
- No reproduction of 6.56 or 82.2%.
- No download of the 336-case benchmark (no public link found).
- No independent replication search beyond GitHub issues, HF metadata and news coverage; none was found.
- The paper was read in full via HTML, but figures were not inspected pixel by pixel; the quantitative tables were read.

Access date: 2026-12-02.

## 05. Literature Review

### 5.1 What the paper claims

**Problem.** Visuomotor policies trained from a few hours of demonstrations are brittle under changes in illumination, surfaces, backgrounds and clutter. Generative augmentation can broaden visual coverage without new trajectories, if edits across head and wrist views depict one coherent 3D scene. (A)

**Contribution.** U1 is a 34B-parameter, pure autoregressive model that maps synchronized multi-view RGB observations plus a language instruction to edited multi-view RGB. It supports five edit types — transfer, replace, add, remove, move — and is co-trained with state-conditioned multi-view scene generation and general T2I/X2I. It is refined with VLM-rewarded GRPO and self-distillation. (A)

**Architecture.** It is initialized from Emu3.5 and uses a 64-layer decoder-only Transformer (hidden 5,120, SwiGLU 25,600, 64 query heads over 8 KV heads), a 282,926-token vocabulary (151,851 text, 131,072 visual, 3 delimiters), and the Emu3.5 IBQ vision tokenizer (16×16 pixels per token). Text and visual tokens share one prediction head. (A)

**Data.** SFT uses 170 sources: multi-view editing (AgiBotWorld-Beta 643K, Galaxea 13.3K, GenieSim recorded 453K, GenieSim simulation 19.6M, InternData-A1 1.32M, RoboCOIN 188K), single-view editing, depth-conditioned multi-view generation (following U0), camera-view editing (GOKU 4.47M, ScanNet++ 6.12M), state-conditioned scene generation (1.12M + 464K + 81.4K + 318K), general T2I 5.40M and X2I 2.42M. RL uses 16.0K three-view prompts. (A)

**Training.** SFT: 10,000 steps, global batch 1,024 packed 8K sequences, Adam, BF16, 8-way tensor/sequence parallelism. GRPO: 130 steps, 128 prompts × 8 rollouts, Gemini 4 Argon reward, 16 nodes × 8 GPUs. ScanAR adaptation: 3,000 full-parameter steps from the RL checkpoint. (A)

**ScanAR.** Row-parallel decoding: first row causal, one commit pass, each later row in one parallel step; decoding depth H×W → H+W. On one H20 at 512×512, 1,024 steps / 57.17 s → 64 steps / 4.37 s (13.1× end-to-end), with a 0.28-point editing-quality drop (6.56 → 6.28). (A)

### 5.2 What the experiments measure

**Editing benchmark.** 336 three-view cases from seven robot datasets, six categories (84 transfer, 42 foreground replace, 84 background/workspace replace, 42 add, 42 remove, 42 move), graded by Gemini 4 Argon on instruction following (IF), original preservation (OP) and multi-view consistency (MVC). U1: IF 6.75, OP 6.38, MVC 6.54, Avg 6.56. Nano Banana 2.1: 6.68 / 6.74 / 6.15 / 6.52. GPT-Image-2.5-Sunburst: 6.35. The paper acknowledges a single judge and says small gaps should be read cautiously. (A)

**RoboDojo.** 12 Generalization-suite tasks on a bimanual ARX-X5 in Isaac Sim; 100 official demos per task; 3 seeds × 25 episodes = 75 rollouts per task/split, 900 per split per policy. Base vs Aug (U1 edits at p_aug=0.5): Random SR 4.4% (40/900) → 16.3% (147/900); Clean 24.6% (221/900) → 24.4% (220/900); Random progress 9.2% → 21.9%. (A)

**Real robot.** Five bimanual tasks (Store Condiments, Pack Fruit, Pack Phone, Charge Earbuds, Shelve Book); 1–8 hours of demos per task; Base vs Aug, 10K steps, batch 384, p_aug=0.5; 3 rollouts per layout (1 ID + 3 OOD) per policy = 120 physical trials. OOD SR 5/45 (11.1%) → 37/45 (82.2%); OOD progress 48.3% → 93.6%; ID SR 10/15 (66.7%) → 13/15 (86.7%). (A)

### 5.3 Critical appraisal

- **The benchmark is self-built; no public release was found.** The 336 cases are drawn from the same seven robot datasets that supply training data. The paper does not state a held-out episode split or a leakage check. The 6.56 vs 6.52 overall lead is 0.04 on a 1–10 scale with a single judge; the MVC lead (0.39) is the more credible part. No human evaluation is reported. (A for the design; C for independence)
- **The baselines are adapted, not native.** Single-image editors edit vertically stacked three-view composites with an added cross-view prompt; U1 processes three views natively. This is a reasonable attempt at a fair comparison, but it gives U1 an architectural advantage that the paper does not quantify. (A/B)
- **The simulation average hides task heterogeneity.** Clean is flat overall, but per-task Clean regressions exist (Sweep Blocks 12.0% → 4.0%, Stack Bowls 84.0% → 78.7%, Arrange Largest Number 10.7% → 6.7%, Hang Mugs 13.3% → 12.0%). Random gains are concentrated in Stack Bowls, Pour Liquid, Fold Clothes and Store Laptop; Hang Mugs and Sweep Blocks stay at 0%. The “4.4 → 16.3” headline is true, but it is not a uniform gain. (A)
- **The real-robot result is large but small-n.** 37/45 vs 5/45 OOD trials; Wilson 95% CIs are approximately [68.7%, 90.7%] vs [4.8%, 23.5%], so the effect is statistically credible, but it rests on 3 trials per layout and 5 tasks, with no blinding or independent evaluator described. (A/B)
- **The paper's limitations are thin.** The conclusion mentions original-content preservation and proposes temporal consistency, synthetic trajectories and broader robots/cameras as future work. There is no dedicated limitations section on judge bias, data leakage, compute or licensing. (A)
- **Reproducibility is partial.** Code and weights are released under Apache-2.0; the paper's full training data (including in-house dual-arm recordings and a 19.6M-sample simulation corpus) is not. The training recipe needs 128 GPUs for GRPO and eight 80 GB+ GPUs for SFT; the released `guides/training.md` shows a 34B AR run at 102 s/step, 81 GiB peak on 8×H20 141 GB. A third party can fine-tune on open data but cannot reproduce the paper's numbers. (A/C)
- **The predecessor comparison is not apples-to-apples.** U0 is described as a 38B model in its paper, 34B in its repo, and has 4B variants; it uses depth-guided transfer and reports pi_0.5 OOD 36.9% → 63.2%. U1 uses direct RGB, five edit types, and reports XR-1 11.1% → 82.2%. Different policies, tasks and metrics; do not rank the two by the headline numbers. (A/C)

## 06. Repository Investigation

### 6.1 Release shape

The repository is small and readable: 173 tree entries, 3 commits (2026-12-01 initial release, 2026-12-02 technical report, 2026-12-02 arXiv link), 9 stars, 0 forks, 0 open issues, Apache-2.0, 64 MB including a 50 MB technical-report PDF. There is **no CI workflow** in the tree. (A)

Layout: `src/xr_u1/` (tokens, prompts, processing, models, scanar, generation, vllm, train, serve), `configs/` (train/data), `guides/` (inference, training, web service, tasks), `examples/`, `scripts/`, `tests/`. The README's repository-layout block lists `tokens.py`, `vllm/`, `train/`, `tests/`; all are present. (A)

### 6.2 The interface that matters for JCHENG

`src/xr_u1/prompts.py`:

- `SCENE_GEN_VIEWS = ("head", "left_wrist", "right_wrist")` and `ARM_TYPES = ("AgiBot G1", "AgiBot G2", "ARX Robot", "AgileX Aloha")` (lines 95–96). There is **no PiPER, ArmPi or single-arm arm type**. (A)
- `scene_gen` requires the six-key bimanual proprioception (`left_ee_pos`, `left_ee_quat_xyzw`, `left_gripper_pos`, and the right-side trio); it validates a unit quaternion and writes the arm-specific quaternion sign. (A)
- `scene_edit` accepts **1–8 views** (`if not 1 <= len(images) <= 8`, line 233), but the prompt is a flat sequence of image placeholders (`VIS * len(images)`, lines 240–243) with **no view labels**. The model must infer view roles from order; training rows are three-view head/left/right. (A)
- `multi_view_consistency()` returns `High` only for lighting edits and `Low` otherwise (lines 225–228), and `scene_edit` writes that tag into the inference prompt. The paper says “inference always requests High.” This is a code/paper mismatch; the test helper `pack_mvc` in `tests/test_prompts.py` encodes the Low/High training rule, so the code is internally consistent with training rows, not with the paper's stated inference behavior. The quality impact is unmeasured. (A/C)

`src/xr_u1/processing.py`:

- Input views are resized to about 512×512 with sides rounded to multiples of 16 (lines 24–38); `scene_edit` resizes every view to the **first view's size** before encoding (prompts.py lines 236–239). For a top + wrist pair with different aspect ratios, this can distort the wrist view. (A)
- The image block is `<|image start|>H*W<|image token|> rows... <|image end|>`; visual token ids are `151854 + code` (processing.py lines 90–128). (A)

### 6.3 Generation and serving

`src/xr_u1/generation/hf.py` loads stock `Qwen3ForCausalLM` via `AutoModelForCausalLM.from_pretrained(..., device_map="cuda")` (lines 151–163), runs the conditional and unconditional CFG branches as a batch of two (lines 217–222), and supports both AR and ScanAR decode paths. `src/xr_u1/scanar/rules.py` defines the row-parallel attention rule once for training and inference (lines 5–18, 143–157). (A)

`src/xr_u1/serve/backend.py` exposes `POST /v1/completions`; `src/xr_u1/serve/gateway/api.py` exposes `/api/generate`, `/api/jobs`, `/api/enhance`, `/api/sampling_defaults`, `/api/scene_gen/robots`, `/api/records`, `/health`. The gateway has CORS `allow_origins=["*"]` (line 80), no authentication, one worker and in-memory jobs; the default host is `127.0.0.1` (line 253). Run it on a private GPU host, not a public interface. (A)

### 6.4 Tests, dependencies and maintenance

`tests/` contains prompt-vs-training-row tests (`test_prompts.py`), ScanAR layout/decoding consistency (`test_scanar_consistency.py`), train-config parsing (`test_train_config.py`), gateway behavior with a fake backend/VLM (`test_gateway.py`), and vLLM helpers. These are unit tests, not quality tests; there is no CI, no model-card test, and no benchmark harness in the repo. (A)

Dependencies are pinned: `torch>=2.8,<2.9`, `transformers>=4.57,<4.58`, optional `vllm==0.11.0`, Python ≥3.10. The vLLM path requires `xr-u1-vllm-patch` (17 patch files) against vLLM 0.11.0; this is a maintenance risk. (A)

### 6.5 Release metadata

HF metadata: 34,103,460,864 BF16 parameters, `Qwen3ForCausalLM`, Apache-2.0, 15 safetensors shards for AR and 14 for ScanAR; 8 downloads and 3 likes at access. The repo README says the weights are ~68 GB in bf16 and recommends one 96 GB GPU or two 80 GB GPUs. (A)

`ROADMAP.md` still leaves “Hugging Face / ModelScope model cards” unchecked, although the repos and cards exist; treat the roadmap as stale. (A)

## 07. Comparative Analysis

### 7.1 U1 vs U0

| Dimension | U0 | U1 |
|---|---|---|
| Size | Paper says 38B; repo lists 34B and 4B variants | 34B (34.1B on HF) |
| Task family | T2I, X2I, scene generation, transfer, video/interleaved | Multi-view editing (5 types), scene generation, T2I/X2I |
| Conditioning | Depth-guided transfer; structural intermediates | Direct RGB + instruction; no depth/normal intermediate |
| Editing scope | Transfer | Transfer, replace, add, remove, move |
| Downstream evidence | pi_0.5 OOD 36.9% → 63.2% (U0 paper) | XR-1 OOD 11.1% → 82.2% (U1 paper) |
| Released small model | U0-4B variants | None (34B only) |

U1 is the better fit for **editing** because it avoids the depth/normal bottleneck that U0's paper says discarded ~80% of generated samples. U0 remains relevant if a smaller 4B model or video generation is needed, but its results are not directly comparable. (A/C)

### 7.2 U1 vs general image editors

U1's advantage is native three-view processing and MVC; its weakness is OP. The overall 6.56 vs 6.52 is within single-judge noise. A hosted general editor (Nano Banana 2.1, GPT-Image-2.5-Sunburst) is cheaper per image and needs no 96 GB GPU, but it has no multi-view consistency guarantee and must be fed stacked composites. For a **two-view** PiPER cell, the cross-view consistency advantage is exactly what needs to be tested; it cannot be assumed from the three-view benchmark. (A/C)

### 7.3 U1 vs multi-view synthesis / 3D-aware editing

Multi-view synthesis and radiance-field editors enforce geometry via camera poses or per-scene 3D reconstruction. U1 avoids test-time 3D reconstruction and works from uncalibrated RGB, which is attractive for head/wrist rigs. JCHENG's cell is calibrated (top/wrist intrinsics and hand-eye), so a 3D-aware method is also viable; U1 is simpler but not uniquely necessary. (A/C)

### 7.4 U1 vs simulation / classic augmentation

U1 edits **real** demonstrations and keeps action labels valid; simulation domain randomization generates new images but has a sim-to-real gap. Classic photometric augmentation (brightness, contrast, color jitter, background compositing) is far cheaper and already available. U1's value is semantic, cross-view-consistent scene edits (tablecloth, lighting, clutter), not generic pixel noise. A fair MVE must include a classic augmentation control, otherwise the gain cannot be attributed to U1. (A/C)

### 7.5 U1 vs video world models

U1 edits each frame; it does not model temporal consistency. The paper lists “extending cross-view consistency over time” as future work. For policy training, per-frame flicker in lighting/texture could be a nuisance; the paper's real-robot gains suggest it is tolerable, but no temporal metric is reported. A video world model (e.g., U0's interleaved video) is a different tool with different costs. (A/C)

## 08. Critical Findings

1. **U1 is a data engine, not a policy.** The real-robot 82.2% is XR-1 post-trained on U1-edited views; U1 is not in the control loop and adds no inference-time cost. (A)
2. **The headline real-robot result is 37/45 vs 5/45 OOD trials.** The effect is large and the Wilson CIs do not overlap, but it is 45 trials per policy, 3 per layout, with no blinding described. (A/B)
3. **The 336-case benchmark is self-built and single-judge; no public release was found.** U1's overall 6.56 vs 6.52 is a 0.04 margin; the MVC lead is 0.39. No held-out split or leakage check is stated; no human evaluation. (A/C)
4. **The simulation gain is heterogeneous.** 4.4% → 16.3% Random is real, but Clean is flat (24.6% → 24.4%) and several tasks regress; Hang Mugs and Sweep Blocks remain at 0% Random. (A)
5. **Scene generation does not fit PiPER.** It requires bimanual six-key proprioception and one of four bimanual arm types; PiPER is single-arm with a top + wrist rig. (A)
6. **Scene editing is only potentially usable.** The code accepts 1–8 views, but training/benchmark are three-view; there are no view labels; all views are resized to the first; no two-view or single-arm evidence. (A/C)
7. **There is a code/paper consistency-tag mismatch.** The paper says inference always requests `High`; the released `scene_edit` builder writes `Low` for non-lighting edits, and its test asserts the training rule. The effect on output quality is unmeasured. (A/C)
8. **The hardware envelope excludes the local cell.** 34B / ~68 GB bf16; one 96 GB GPU or two 80 GB GPUs; training eight 80 GB+ GPUs; GRPO 128 GPUs. The 3060 6 GB and Orin are out. (A)
9. **Reproducibility is partial.** Code/weights are Apache-2.0; the full training mixture (including in-house data and 19.6M simulated edits) is not released, and no public release of the 336-case benchmark was found; no independent replication was found. (A/C)
10. **The “first general embodied editor” claim is author-scoped.** It is “to our knowledge” and supported by a self-built benchmark; the related-work comparison is reasonable but not independent. (B/C)
11. **Temporal consistency is unaddressed.** Per-frame edits can flicker; the paper lists it as future work. (A)
12. **What would change the conclusion:** a two-view PiPER edit-coherence study; an independent benchmark/human evaluation; a smaller distilled U1 or a hosted API; a released benchmark and training data; a policy-level gain on a two-camera single-arm cell. None exists today. (C/D)

## 09. Engineering Applicability

### 9.1 Hardware

Not runnable locally. The model is 34.1B BF16 (68 GB); the README recommends one 96 GB GPU or two 80 GB GPUs, and `guides/training.md` measures 81 GiB peak for 34B AR fine-tuning on 8×H20 141 GB. The workstation's 3060 6 GB cannot hold the 34B model; the Orin is an inference/perception host and is not a 34B serving target. A cloud 96 GB GPU (H20/H100/A100-80 with `--tp 2`) is the minimum. (A)

### 9.2 Embodiment

The **scene generation** path is not applicable: it needs bimanual left/right end-effector poses, quaternions and gripper apertures, and one of four bimanual arm types. The PiPER cell has one execution arm and one read-only teach arm; the teach arm is not in the transform tree. (A)

The **scene editing** path is the only candidate. It accepts 1–8 views and does not require proprioception. For a top + wrist pair, it would run as a two-view edit; but the model was trained on three-view head/left/right triplets, and the released code has no view labels. The edit types that preserve action labels — background, tablecloth/workspace material, lighting, non-obstructing clutter — are the relevant ones. Moving or removing manipulated objects would invalidate the recorded actions and must be excluded. (A/C)

### 9.3 Data and cost

A 51-episode / 25,541-frame M2 set is small by U1's standards but enough for an MVE. U1-ScanAR's three-view edit is ~14 s on one H20 with vLLM (10.5 s with `--tp 2`); a two-view edit should be somewhat cheaper, but this is an estimate, not a measurement. At ~10 s/edit, 500 edits ≈ 1.4 GPU-hours; the full 25k frames ≈ 70 GPU-hours. At a rough $2–4/GPU-hour, the compute is ~$150–300 for a full pass, plus engineering and evaluation. This is a desk estimate (C), not a quote.

### 9.4 Safety and integration

U1 is offline. It writes images and metadata; it must not be placed in the L2/L3 runtime, must not publish DDS, must not hold a lease, and must not call `ExecuteMotion`. Any synthetic dataset must be labelled `source_class=synthetic` (or an explicit edited-real class), carry provenance to the U1 checkpoint and the source episode, and never be reported as hardware validation. The existing `jcheng-learning` data contract already separates own-real and synthetic; the edited data should be a **new dataset_id**, not an in-place mutation of the own-real set. (A)

### 9.5 Expected gain and rollback

The expected gain is plausible but unproven for a two-view single-arm cell: the paper's gains are three-view bimanual. The rollback is simple: keep the original dataset and train a baseline; synthetic data lives in a separate dataset; no L2/L3 code changes. If the MVE fails, delete the synthetic dataset and keep the baseline.

## 10. Recommended Approach

**Recommended: defer adoption; run a gated two-stage offline MVE only if augmentation is funded.**

1. **MVE-0 — two-view coherence audit.** Generate edits for 20–30 PiPER episodes (about 100 frames each) with U1-ScanAR on a rented 96 GB GPU. Edit only background, tablecloth/workspace material, lighting and non-obstructing clutter. Have a human (and, as a secondary check, a VLM) score: does the edit apply in both views, is the robot unchanged, are the task objects unchanged, is the wrist view geometrically plausible? Acceptance: ≥80% coherent edits and zero robot/object changes in the accepted set; failure: <50% coherent or any systematic robot/object drift. No policy training yet.
2. **MVE-1 — policy augmentation.** Only if MVE-0 passes. Train SmolVLA-450M on the M2 recipe with three arms: original data; classic photometric augmentation; U1-edited data at p_aug=0.5. Evaluate on held-out real episodes under unseen lighting/tablecloth/clutter with operator authorization. Acceptance: OOD success/progress gain over both controls with ID non-inferiority; failure: no gain, ID drop, or action-invalidating edits. Use the existing `ep_0050` holdout and a pre-registered evaluation.

**Alternatives.**

- **Hosted general editor** (Nano Banana 2.1, GPT-Image-2.5-Sunburst) on stacked two-view composites: cheaper, no 96 GB GPU, but no cross-view consistency guarantee. Use as a control, not a replacement.
- **Classic photometric augmentation**: cheapest; include as the primary control so any U1 gain is attributable.
- **U0-4B**: a 4B variant could fit a 24 GB GPU (not the 6 GB 3060); it is a different model with depth-guided transfer and no U1 editing evidence. Monitor, do not adopt on the basis of U1's results.
- **Wait for a smaller U1 / hosted API**: the project page has a beta-access form (Wenjuanxing), but no public API exists today.

**Rejected.**

- Local deployment on the 3060 or Orin.
- `scene_gen` on PiPER (bimanual only).
- U1 as a policy, runtime world model, or L2 component.
- Full fine-tuning (8×80 GB+; GRPO 128 GPUs).
- Editing the robot pose or manipulated objects; that would invalidate actions.

## 11. Experimental Design

**MVE-0: two-view PiPER edit-coherence audit (not run).**

| Item | Design |
|---|---|
| Hypothesis | U1-ScanAR can apply background/tablecloth/lighting/clutter edits to a top + wrist pair coherently enough for policy augmentation. |
| Baseline | Source frames; a classic photometric augmentation as a sanity control. |
| Independent variables | Edit type (lighting, tablecloth/workspace, background, clutter); p_aug (0, 0.5). |
| Controlled variables | Same 20–30 episodes, same frames, same checkpoint, same seed; robot and task objects must remain unchanged. |
| Environment | Offline; one 96 GB GPU (or 2×80 GB) with U1-ScanAR; no real-robot motion during generation. |
| Metrics | Human coherence rate (primary), VLM coherence rate (secondary), robot/object change rate, wrist-view plausibility, action-label validity. |
| Acceptance | ≥80% coherent edits; 0 accepted edits that move the robot or a task object; ≤5% wrist-view implausibility. |
| Failure | <50% coherent, or systematic robot/object drift, or wrist-view collapse. |
| Recording | Checkpoint SHA, prompts, seeds, source episode IDs, output hashes, human/VLM scores; dataset provenance. |
| Rollback | Delete the synthetic set; keep the own-real set untouched. |

**MVE-1: SmolVLA augmentation comparison (not run).**

| Item | Design |
|---|---|
| Hypothesis | U1-edited two-view data improves OOD success of SmolVLA-450M on the PiPER cell without ID degradation. |
| Baseline | M2 recipe on the original 51 episodes (`piper-x-own-real-v1.yaml`). |
| Controls | Classic photometric augmentation; hosted general editor on stacked two-view composites (optional). |
| Treatment | U1-edited views at p_aug=0.5, same M2 budget (1,000 optimizer updates, grad-accum 8), same seed(s). |
| Environment | Train on the 3060 6 GB (SmolVLA-450M); evaluate on held-out real episodes with operator authorization. |
| Metrics | OOD success and progress on unseen lighting/tablecloth/clutter; ID success; action validity; training cost. |
| Acceptance | OOD gain over both controls with ID non-inferiority; no action-invalidating edits; within budget. |
| Failure | No OOD gain, ID drop, or a data-integrity failure. |
| Recording | Per-run config, dataset hashes, seeds, checkpoint hashes, evaluation logs; synthetic labels. |
| Rollback | Revert to the baseline policy; keep the original dataset; delete the synthetic dataset. |

Both MVEs are **designed, not run**. No real-robot motion is part of MVE-0; MVE-1's evaluation requires a separate operator authorization.

## 12. Limitations & Uncertainties

- **No model execution.** All U1 numbers are from the paper/project page, not from this machine. The 6.56 and 82.2 are author-reported. (A for source; C for independent confirmation)
- **No benchmark reproduction.** No public release of the 336 cases was found; the judge is Gemini 4 Argon (closed); no human evaluation. The 0.04 overall lead is within judge noise.
- **No held-out split statement.** The benchmark cases come from the same seven datasets used in training; leakage cannot be ruled out from the paper alone.
- **Small real-robot sample.** 45 OOD trials per policy, 3 per layout, 5 tasks; the effect is large but the protocol does not describe blinding or inter-rater agreement.
- **Simulation heterogeneity.** The Clean average is flat and several tasks regress; the headline Random gain is concentrated in a few tasks.
- **Two-view/single-arm use is inferred.** The code accepts 1–8 views, but there is no two-view or single-arm evidence; the prompt has no view labels and resizes to the first view.
- **Code/paper mismatch.** The consistency tag is `Low` for non-lighting edits in the released prompt builder; the paper says inference always requests `High`. The quality impact is unknown.
- **Temporal consistency is unaddressed.** Per-frame edits can flicker; no temporal metric is reported.
- **Training data and benchmark are not released.** Code/weights are Apache-2.0; the full mixture is not released, and no public release of the 336 cases was found. Full reproduction is not possible.
- **Dependency risk.** vLLM 0.11.0 patches and pinned torch/transformers versions; the repo has no CI.
- **U0 size discrepancy.** U0's paper says 38B; its repo says 34B and lists 4B variants. The “successor” relation is documented by U1's README, not independently verified.
- **No independent replication.** The release is one day old at access; GitHub has 0 issues, HF has 8 downloads. Chinese coverage is announcement-level.

What would close the gaps: a 2-view PiPER coherence study; an independent benchmark/human evaluation; a released 336-case benchmark; a smaller distilled U1; a hosted API; a policy-level gain on a two-camera single-arm cell.

## 13. References

1. X. Li et al., “Xiaomi-Robotics-U1: Controllable Multi-View Generation and Editing for Embodied Intelligence,” arXiv:2612.01730v1 [cs.RO], 2026-12-01. <https://arxiv.org/abs/2612.01730>
2. Xiaomi Robotics, `Xiaomi-Robotics-U1` repository, commit `47cac37fb9df1d219e2dfaa6d4445a429737bd32`, 2026-12-02. <https://github.com/XiaomiRobotics/Xiaomi-Robotics-U1>
3. Xiaomi Robotics, U1 project page. <https://robotics.xiaomi.com/xiaomi-robotics-u1.html>
4. Hugging Face, `XiaomiRobotics/Xiaomi-Robotics-U1` and `XiaomiRobotics/Xiaomi-Robotics-U1-ScanAR`, Apache-2.0, 34,103,460,864 BF16 parameters, accessed 2026-12-02. <https://huggingface.co/XiaomiRobotics/Xiaomi-Robotics-U1>
5. Xiaomi Robotics, `Xiaomi-Robotics-U0` repository, commit `e722003980958f242203af265718ee980b834deb`; arXiv:2607.11643. <https://github.com/XiaomiRobotics/Xiaomi-Robotics-U0>
6. Xiaomi Robotics, `Xiaomi-Robotics-1` repository, commit `0dd7aef8dc87296246aae812a1f59ccb708e5546`; arXiv:2607.15330. <https://github.com/XiaomiRobotics/Xiaomi-Robotics-1>
7. RoboDojo, repository commit `87c83151bcd040c9d22dfeb81873321b60e4f477`; benchmark page. <https://robodojo-benchmark.com/leaderboard>
8. BAAI, Emu3.5 (vision tokenizer and tokenizer lineage), Apache-2.0. <https://github.com/baaivision/Emu3.5>
9. vLLM 0.11.0, Apache-2.0. <https://github.com/vllm-project/vllm>
10. JCHENG internal: `jcheng-perception/docs/CELL_FRAME.md` (local `c03b8a4`), `jcheng-learning/configs/m2/piper-x-own-real-v1.yaml` (local `cf03b7f`), `jcheng-learning/docs/ARCHITECTURE.md`, `jcheng-learning/docs/DATA.md`.
11. Prior JCHENG research: [Mibot-RUA on the RoboDojo agent track](20261127-mibot-rua-robodojo-agent-track.md); [Manifold AI / WorldScape](../references/manipulation/manifold-ai-worldscape.md).
12. Source record for this report: [references/manipulation/xiaomi-robotics-u1.md](../references/manipulation/xiaomi-robotics-u1.md).

---

Evidence grades: **S** reproduced on this system · **A** direct primary source or code · **B** credible indirect evidence · **C** inference from existing evidence · **D** unverified hypothesis.
