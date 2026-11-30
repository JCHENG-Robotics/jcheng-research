# nanoAstra — paper, code and model release

Source record for the nanoAstra investigation report
[`reports/20261130-nanoastra-vlm-manipulation.md`](../../reports/20261130-nanoastra-vlm-manipulation.md).
Facts, read scope and access date only; the report carries the judgement and the
evidence grades.

## Identity

| Item | Value |
|---|---|
| Paper | *A Glimpse of Training VLMs as Foundation Models for Robotic Manipulation* |
| Authors | Meng-Hao Guo, Yi Zhang, Zhe-Han Mo, Han-Zheng Wang, Jia-Jun Wang, Xin-Sheng Chen, Jiaxi Song, Yi-Xuan Deng, Jia-Ning Li, Xuanyu Chu, Hengrui Zhang, Huan-ang Gao, Yongming Rao, Shi-Min Hu |
| Affiliations | Tsinghua University; Tencent Hunyuan (README author block; the arXiv page itself shows no affiliations) |
| arXiv | `arXiv:2611.29338` v1, submitted 2026-11-22 09:15:32 UTC, cs.RO; no DOI or venue at access |
| Project page | <https://nanoastra.github.io> |
| Code repo | `Hugo-AGI/nanoAstra`, `main` = `5a99fb76664c51df95843fda4fa6cbd69e7edc12` ("Add the code and RoboTwin 2.0 evaluation", 2026-11-25T02:29:02Z); previous `ef1c27e1` ("Add README", 2026-11-24T03:52:20Z) |
| Weights | `Hugo-AGI/nanoAstra` on Hugging Face, `sha` `355ab76f3705fc9f3304cd64668662c8a0d6590f`, last modified 2026-11-25T02:55:15Z; base model `Qwen/Qwen3.5-9B` |
| License | Code MIT (`LICENSE`, "Copyright (c) 2026 nanoAstra"); weights Apache-2.0 (model-card metadata); gated `false` |
| Benchmark dependency | `RoboTwin-Platform/RoboTwin` submodule pinned at `96c1feab536306b50c26af200044fcdf126e8904` |
| Access date | 2026-11-30 |
| Repository stats | 40 stars, 3 forks, 3 open issues, 2 commits, no tags or releases, no `.github/` CI (GitHub API, 2026-11-30) |
| Model stats | 129 downloads, 5 likes (Hugging Face metadata via `hf-mirror.com`, 2026-11-30) |

## What was read

### Paper

- arXiv abstract page and the HTML v1: sections 1–3 in full (Introduction;
  nanoAstra, including data processing and CP-SFT; Experiments, including
  settings, benchmarks, RoboTwin 2.0, RoboDojo, training monitoring and failure
  analysis); section headings of 4–5.
- Not read: a PDF appendix (the HTML v1 ends at Conclusion + References), any
  supplementary material, the training data, or the cited baseline papers except
  as nanoAstra describes them.

### Code (`5a99fb7`, static reading from a shallow clone)

| Area | Files |
|---|---|
| Policy interface | `nanoastra/prompt.py`, `nanoastra/steps.py` |
| Closed loop | `nanoastra/agent.py`, `nanoastra/client.py`, `nanoastra/streaming.py` |
| Benchmarks | `nanoastra/robotwin/env.py`, `nanoastra/robotwin/seeds/*.json` (50 tasks, 20 seeds each), `nanoastra/overlay.py` |
| Entry points | `scripts/eval_robotwin.py`, `scripts/summarize.py`, `scripts/serve.sh` |
| Tests | `tests/test_prompt.py`, `tests/test_steps.py`, `tests/test_streaming.py`, `tests/test_overlay.py` (13 test functions) |
| Packaging | `README.md`, `requirements.txt`, `pytest.ini`, `LICENSE`, `.gitmodules` |

### Model

- Model card and metadata read via `hf-mirror.com`; `huggingface.co` timed out
  after 20 s on 2026-11-30. Four `safetensors` shards totaling 18,819,721,120
  bytes (≈17.5 GiB).

## Paper facts (authors' report)

- **Training data**: 5,310.5 h from ABC-130K (1,203.4 h), AgiBot (990.0 h),
  HiFi-UMI (1,784.6 h) and HY-UMI (1,332.5 h); ~818K episodes; 14.9M semantic
  action samples. The paper states no simulated trajectories, no RoboTwin
  demonstrations and no benchmark-specific fine-tuning.
- **Token mix**: ~3.65B trainable tokens; 2.29B robot (62.7%), 1.36B general VQA
  (37.3%, Honey-Data-V2, 1.55M examples).
- **Training**: initialized from Qwen3.5-9B; full fine-tune, one epoch, 56 H20
  GPUs; global batch 56 packs (~188 samples); lr 1e-5 cosine, weight decay 0.1;
  8,192-token sequences; 392 visual tokens per image.
- **Method**: demonstrations segmented at gripper transitions, pauses, sharp
  turns and large wrist rotations; clips captioned by Qwen3.5-122B-A10B with
  action, object and target; response pairs a `progress` description with
  ordered `steps` of parameterized primitives (translate, rotate, gripper,
  wait; the code also accepts `point` and `home`). CP-SFT uses a robot-specific
  system prompt plus general-VQA co-training; objective is cross-entropy plus a
  Wasserstein Number Token Loss (λ = 0.3).
- **RoboTwin 2.0 zero-shot** (50 tasks × 10 runs): nanoAstra-9B 17.8%; LingBot-VLA-2.0
  10.8; Qwen3.8-27B (thinking) 10.8; Qwen3.5-9B (thinking) 8.2; Qwen3.5-35B-A3B
  and 397B-A17B (thinking) 9.0 each; Qwen3.8-27B (no thinking) 3.6; Qwen3.5-9B
  (no thinking) 3.2; Qwen3.5-35B-A3B 3.4; 397B-A17B 4.0; DM0.5 2.4;
  Xiaomi-Robotics-1 2.0; π0.5 1.4; DreamZero 0.2; LingBot-VA 0.0.
- **RoboDojo Open** (8 tasks, 400 episodes/model): 4.75% SR, 5.06 score; untuned
  Qwen3.5-9B 0.25%; Qwen3.5-35B-A3B 0.75%; most VLA/WAM baselines 0.00%;
  Xiaomi-Robotics-1 0.25%.
- **Capability retention** (initial → final): MMMU 58.6 → 53.1; ERQA 47.3 → 41.0;
  CV-Bench-2D 82.2 → 81.6; CV-Bench-3D 92.6 → 87.6; training-loss EMA ~0.35.
- **Latency** (Table 2): H20 1.69 s inference for 3.5 commands vs 2.66 s motion
  (I/M 0.64); RTX 4090 3.89 s vs 2.87 s (I/M 1.36). Baseline I/M ratios:
  π0.5 0.037, StarVLA 0.073, X-VLA 0.084, Fast-WAM 0.32, Motus 2.01,
  LingBot-VA 6.67, Qwen3.5-9B (thinking) 42.8.
- **Streaming**: idle time 35.0% → 6.9%; wait 2.1 → 0.2 steps; success 11.2%
  (blocking) → 12.9% (streaming), 5 runs/task.
- **Failure analysis**: a microwave door is opened with straight-line
  translations and only partially opens; progress can regress to a completed
  subtask and drift to a distractor shoe; the authors attribute this to
  accumulated motion-parameterization and task-state-estimation errors.
- **Scope**: no real-robot experiments; all evaluation is in simulation
  (RoboTwin 2.0 and RoboDojo). No ablation isolates semantic action modeling or
  CP-SFT: the comparisons are an untuned Qwen3.5-9B and other models.

## Code facts

- **Modes and budgets** (`nanoastra/agent.py`): `MODES = ("streaming", "blocking", "paused")`
  (line 19); `MAX_TURNS = {"streaming": 150, "blocking": 150, "paused": 45}` (line 20);
  `ACTION_SECONDS = 0.06` per recorded action frame (line 21); the closed-loop
  time limit is `env.step_limit * ACTION_SECONDS` (line 63).
- **Latency model** (`nanoastra/streaming.py` lines 36–43): `Latency(first_token_s=0.162,
  per_prompt_token_s=0.000089, per_output_token_s=0.00645)`, documented as
  "nanoAstra-9B served by vLLM on a single H20". Streaming starts each step at
  its token-arrival time; `PREFILL_STEPS = 2` (line 28).
- **Reply contract** (`nanoastra/prompt.py` lines 17–54): one JSON object with
  `progress` and `steps`; each step is `{"left": [...], "right": [...]}`; per-arm
  commands `move x|y|z <cm>`, `rotate roll|pitch|yaw <deg>`, `point down|forward|down45`,
  `gripper open|close|<0..1>`, `home`, `wait`; `"done"` requests a stop.
  Parsing is lenient about case/spacing/units (`nanoastra/steps.py` lines 32–38).
- **Sampling** (`nanoastra/client.py` lines 19–25): `temperature 0.6, top_p 0.95,
  top_k 20`, thinking disabled via `chat_template_kwargs`.
- **Observation** (`nanoastra/robotwin/env.py`): state exposes each arm's grasp
  point (cm), approach and finger-axis unit vectors, measured and commanded
  gripper opening (lines 377–383); the overview image gets coordinate guides,
  grasp-point rings and a legend (`nanoastra/overlay.py`; `env.py` lines
  398–416); the wrist-camera URDF mount is patched in a temporary copy (lines
  96–101, 111–132). `REACH_TOLERANCE = (1.5, 8.0)` cm/deg (line 106).
- **Protocol** (`nanoastra/robotwin/env.py` lines 214–228): RoboTwin's expert
  solves a seed before the policy runs on it; success is RoboTwin's own
  `check_success`; seeds are fixed in `seeds/*.json` (20 per task); instructions
  come from the unseen set (module docstring).
- **Release completeness**: evaluation code only. No training script, no
  dataset, no baseline adapters. `requirements.txt` contains simulator-side
  deps only (`numpy`, `pillow>=10.1`, `pyyaml`, `transforms3d`,
  `imageio[ffmpeg]`); `vllm==0.27.1` appears only in the README's serve
  instruction.
- **README claims**: `paused` reproduces the paper (10 runs/task); blocking and
  streaming use 5 runs/task; "replies take as long as they would at H20
  latency, so these results do not depend on your hardware".

## Issues (GitHub API, 2026-11-30)

| Issue | Title | Opened | State |
|---|---|---|---|
| #1 | Verify evals on Papers with Code (Hugging Face open-source team, metadata request) | 2026-11-24 | open, 0 comments |
| #2 | 请问会开源数据吗？ (will the data be released?) | 2026-11-27 | open, 0 comments |
| #3 | Question regarding zero-shot evaluation of π0.5 and LingBot-VA on RoboTwin 2.0 (checkpoints, action-space mapping, normalization, chunking, adapters) | 2026-11-29 | open, 0 comments |

## Model-card facts

- License `apache-2.0`; base model `Qwen/Qwen3.5-9B`; pipeline tag
  `image-text-to-text`; tags include `robotics`, `vision-language-model`,
  `manipulation`.
- The card restates the 5,000+ h training, the 17.8% RoboTwin 2.0 zero-shot
  result, the JSON reply format and the requirement to use the robot system
  prompt with thinking off.
- Four weight shards: `model-00001-of-00004.safetensors` 4,942,706,120 B;
  `-00002` 4,987,757,928 B; `-00003` 4,954,810,240 B; `-00004` 3,934,446,832 B.

## Access boundary

`huggingface.co` was unreachable from this host on 2026-11-30 (HTTP 000 after a
20 s timeout); the metadata and card above come from `hf-mirror.com`, which
served them. No weight file was downloaded. No RoboTwin installation, GPU
inference, simulator run or robot test was performed. The paper's success rates
and latency figures are the authors' self-report.
