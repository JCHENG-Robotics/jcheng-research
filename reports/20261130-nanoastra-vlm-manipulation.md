# nanoAstra — a VLM that emits semantic action steps, and what the release actually supports

> Report status: **draft**. Date: 2026-11-30.
> Author: ZCode research agent. Reviewer: pending.
> Decision this informs: whether JCHENG should adopt, borrow or reject nanoAstra
> for the Piper X fixed-cell program, and which part (if any) to prototype first.
> Research boundary: public web only. arXiv:2611.29338 v1 abstract and HTML
> (2026-11-22); GitHub `Hugo-AGI/nanoAstra` at `5a99fb7` read statically from a
> shallow clone (2026-11-30); Hugging Face metadata and model card via
> `hf-mirror.com` because `huggingface.co` timed out; project page; issues #1–#3.
> No PDF appendix, no training data, no training code (none published), no
> RoboTwin run, no GPU inference, no robot. Every success rate is the authors'
> self-report, not an independent replication.

## 01. Executive Summary

**nanoAstra is a 9B vision-language model that drives a robot through its native
text interface.** At each decision point it writes one JSON object holding a
`progress` description and `steps` built from parameterized primitives such as
`move x +5.0`, `rotate yaw -15`, `gripper close`, `point down`, `home` and
`wait`. There is no separate action head: the policy is the VLM's text output,
parsed and executed by a thin harness. Code (MIT) and weights (Apache-2.0,
initialized from Qwen3.5-9B) are public, and the RoboTwin 2.0 evaluation harness
is included. (A)

**The headline result is real as a report but weaker than it reads.** The paper's
17.8% zero-shot success on RoboTwin 2.0 is the `paused` protocol, where the
simulator waits for the model; the released harness reports 11.2% (blocking) and
12.9% (streaming) when the simulator keeps running. Those two closed-loop numbers
are not measured inference on the evaluation machine: a hard-coded H20 latency
model supplies the token-arrival times. (A) The paper contains no real-robot
experiment at all, despite training on real data (A), and no ablation isolates
either of its two named contributions — semantic action modeling and CP-SFT. (A)

**For JCHENG the model is not adoptable and not reproducible at our scale.**
It was trained on 5,310.5 h of external robot data and one full fine-tune epoch
on 56 H20 GPUs; the weights are 18.8 GB. Our accepted M2 dataset is 51 episodes
/ 25,541 frames (≈0.24 h of frames at 30 fps), and the operator laptop's RTX 3060
cannot hold the model in bf16. (A for the release facts; C for the compute
estimate.)

**Recommended: do not adopt or reproduce nanoAstra. Borrow its semantic-step
schema as a candidate annotation/intent format, and borrow its protocol
discipline — report paused, blocking and streaming separately, measure idle time,
keep fixed seeds and per-episode traces. Keep the frozen M2 SmolVLA path.** The
main risk is the opposite: treating a simulation-only, paused-protocol number as
evidence of deployable manipulation capability, and spending effort on a 9B VLM
that our data and hardware cannot support. (C)

## 02. Research Questions

Primary question: what is nanoAstra, what does its release actually evidence, and
does it change the Piper X fixed-cell plan?

Sub-questions:

1. What exactly is the policy interface, and what does it assume about the robot,
   its state and the motion planner?
2. What data and compute produced the model, and is the training reproducible?
3. Which evaluation protocol produced 17.8%, and how does it relate to the
   closed-loop numbers?
4. Is there real-robot or independent evidence?
5. Is any part usable inside the current M2 plan and the L2/L3 boundary?

Constraints: research repository only; no motion, DDS or device access; no GPU
able to serve a 9B model was used; external commands capped at 90 s; motion in
the ecosystem exists only through `jcheng-system` `ExecuteMotion` with lease,
limits and stop latch.

Deliverable: this report, a source record under `references/manipulation/`, and
one pre-registered offline MVE.

## 03. Current System Analysis

The current program is a **fixed cell with Piper X as the execution arm**. The
learning repository carries a `piper_x` robot profile and imports the own-real
capture set; the frozen M2 configuration is the authoritative current plan
(`jcheng-learning/configs/m2/piper-x-own-real-v1.yaml`):

- Dataset `own-real-piper_x-20261129-000004`: 51 operator-recorded teach
  episodes, 25,541 frames after a deduplicating import that re-timed kept frames
  on the 30 fps grid; `state.truth=measured` and `truth_source=bus_read`; root
  hash `sha256:262318c9…`. The training split is frozen in the config and the
  holdout episode never trains.
- Training budget: 1,000 optimizer updates × grad-accum 8 at batch 8
  (effective batch 64), about 2.5 passes over 25,153 training frames — a
  provisional v1 budget, not a tuning result.
- Evaluation: the frozen M2 protocol scores **offline action prediction**
  (`action_mae`, `action_rmse`, per-dimension MAE) on absolute joint positions,
  with a fixed seed and pre/post-processor; it explicitly does **not** measure
  closed-loop success, safety or hardware behaviour
  (`jcheng-learning/docs/m2/EVAL.md`).
- Model family: SmolVLA with a 50-step action chunk (the M2 protocol's
  `chunk_size` row); the training plane produces a policy card and a hashed
  artifact under `/opt/jcheng/models/`, and M3 exposes skill intent only
  (`jcheng-learning/docs/ARCHITECTURE.md`). Motion stays with the system layer.

The research repository already frames the surrounding options: LingBot-VLA 2.0
reaches 93.52% clean / 92.80% randomized on RoboTwin 2.0 **after post-training**
([reference](../references/manipulation/lingbot-vla-v2.md),
[report](20261125-lingbot-vla-sst-foreground-prompting.md)); RoboTwin 2.0 itself
is recorded in [the benchmark reference](../references/datasets-benchmarks/robotwin-2.md);
Contact Harness is the evaluated *frozen-VLM + hand-written skills* alternative
([report](20261128-contact-harness.md)).

The gap to nanoAstra is therefore two regimes apart: our M2 is a small
SmolVLA-class policy trained on 51 episodes and scored by offline joint error;
nanoAstra is a 9B VLM trained on 5,310 h and scored by closed-loop success in
simulation. nanoAstra is a design reference, not a candidate checkpoint for M2.

## 04. Research Methodology

Search terms and synonyms: `nanoAstra`; `semantic action modeling`;
`capability-preserving SFT` / `CP-SFT`; `RoboTwin 2.0 zero-shot`;
`Qwen3.5-9B manipulation`; `VLM native text action interface`.

Sources consulted and versions: arXiv `2611.29338` v1 abstract and HTML;
`Hugo-AGI/nanoAstra` at commit `5a99fb7`; Hugging Face model `Hugo-AGI/nanoAstra`
at `sha 355ab76f…` (metadata and card via `hf-mirror.com`); the project page;
GitHub issues #1–#3; the local LingBot-VLA, RoboTwin 2.0 and Contact Harness
records. Access date 2026-11-30.

Read in full: the paper's Introduction, Method (data processing and CP-SFT) and
Experiments (settings, benchmarks, RoboTwin 2.0, RoboDojo, training monitoring,
failure analysis); the repository's README, `prompt.py`, `steps.py`, `agent.py`,
`streaming.py`, `client.py`, `robotwin/env.py`, `overlay.py`, `eval_robotwin.py`,
`summarize.py`, `serve.sh`, `requirements.txt`, `LICENSE` and tests. Read
partially: the paper's related work and conclusion; RoboTwin's own source (only
the task interface the harness calls).

Exclusions: training code and data do not exist publicly; no weight download
(18.8 GB); no RoboTwin installation; no GPU inference; no independent
replication was found in the sources searched. Social and aggregator pages were
used only to locate primary sources, never as evidence.

## 05. Literature Review

**Problem and motivation.** The paper is framed against a closed model it calls
GPT-6 Astra and asks how such robot-control generalization could be reproduced
openly. That framing is the authors' claim; the existence and behaviour of the
reference model are not verifiable from the release. (A for the framing; D for
the comparison itself.)

**Contribution.** Two mechanisms are claimed. First, *semantic action modeling*:
demonstrations are cut at behavioral decision points (gripper transitions,
pauses, sharp turns, large wrist rotations), each clip is captioned by
Qwen3.5-122B-A10B with action/object/target, and the model learns to emit
`progress` plus ordered semantic steps instead of dense control vectors. Second,
*CP-SFT*: a robot-specific system prompt constrains the response space, while
co-training on 37.3% general VQA tokens limits forgetting. The objective is
cross-entropy plus a Wasserstein Number Token Loss (λ = 0.3) with decimal-place
weighting and sign supervision.

**Assumptions that carry the method.** The model is not acting on raw pixels
alone: it receives each arm's grasp-point coordinates in the task frame,
approach and finger-axis unit vectors, measured and commanded gripper opening,
contrast-stretched images, and an overview image with drawn coordinate guides,
grasp rings and a legend (`nanoastra/robotwin/env.py:377-416`,
`nanoastra/overlay.py`). The simulator supplies a motion planner that turns
relative Cartesian commands into collision-free arm motion (`env.py:447-454`,
`take_action(..., action_type="ee")`). The embodiment is a dual-arm 6-DoF
aloha-agilex with parallel jaws. These are strong assumptions for any real-robot
transfer, and they are exactly the parts the paper does not ablate.

**Training data and compute.** 5,310.5 h from ABC-130K, AgiBot, HiFi-UMI and
HY-UMI; ~818K episodes; 14.9M semantic samples; 3.65B trainable tokens; one
epoch; 56 H20 GPUs; full fine-tuning of Qwen3.5-9B; 8,192-token sequences. The
paper states that no simulated trajectories were used for training and that
there was no benchmark-specific fine-tuning. (A)

**Baselines and statistical strength.** RoboTwin 2.0 table: 50 tasks × 10 runs
in the paused protocol; blocking and streaming use 5 runs/task. The baselines
are π0.5 (1.4%), Xiaomi-Robotics-1 (2.0%), DM0.5 (2.4%), LingBot-VLA-2.0
(10.8%), DreamZero (0.2%), LingBot-VA (0.0%) and several Qwen variants. The
paper does not state whether these numbers were re-run by the authors or copied,
and open issue #3 asks exactly for the checkpoints, action-space mapping,
normalization statistics, control frequency, chunk horizon and baseline
adapters; the thread has no reply. (A for the issue; C for what the silence
implies.) No confidence intervals are reported; the 1.7-point blocking-to-
streaming gap is about four episodes out of ~250. (C, arithmetic.)

**Ablations.** None isolate semantic actions versus dense actions, or CP-SFT
versus plain SFT. The evidence for the two named contributions is comparative
(untuned Qwen3.5-9B 3.2%/8.2% versus 17.8%) and therefore not causal. (A)

**Limitations the authors admit.** Partial capability loss (MMMU −5.5, ERQA
−6.3, CV-Bench-3D −5.0), error accumulation in motion parameterization and
task-state estimation, articulated objects opened with straight-line motion, and
progress that can regress to a completed subtask. They propose object-centric
primitives and explicit subtask tracking as future work. (A)

**Reproducibility.** Evaluation code and weights: yes. Training code: no.
Training data: no; issue #2 asks and is unanswered. Baseline adapters: no.
There is no CI and no release tag. The claim "open, reproducible" holds for the
benchmark loop, not for the model. (A)

**Transfer cost.** A real robot would need the privileged state the simulator
hands over for free (end-effector pose and gripper feedback), the drawn
workspace guides, a calibrated Cartesian-to-joint motion layer, and collision
handling. The fixed cell removes some variability but not the calibration or the
safety work. (C)

## 06. Repository Investigation

**Release shape.** Two commits: README on 2026-11-24, code and RoboTwin 2.0
evaluation on 2026-11-25. Top-level tree: `nanoastra/` (agent, client, overlay,
prompt, steps, streaming, robotwin), `scripts/` (eval, summarize, serve),
`tests/`, `assets/`, `requirements.txt`, `pytest.ini`, `LICENSE`, `.gitmodules`.
There is **no training script, no dataset, no baseline adapter and no
`.github/` CI**. 40 stars, 3 forks, 3 open issues, no tags or releases
(2026-11-30). (A)

**Call chain.** `scripts/eval_robotwin.py` builds `Agent(ChatClient(...), mode)`
and `RoboTwinEnv(task)`; for each episode it resets a fixed seed and calls
`agent.run_episode`. `Agent` observes, renders the system prompt and turn text,
calls the OpenAI-compatible vLLM endpoint, parses the first JSON object
(`prompt.parse_reply`), turns `steps` into commands (`steps.parse_steps`) and
executes them (`steps.execute_steps` → `env.execute` → RoboTwin `take_action` in
end-effector mode). Each episode writes the images, `trace.json`, `result.json`
and a video; reruns skip finished episodes. (A)

**Execution modes.** `streaming` starts each step when its tokens arrive and
prefills the remaining steps into the next reply; `blocking` waits for the whole
reply; `paused` freezes the simulator during inference, "as in RoboTwin's own
evaluation loop" (`scripts/eval_robotwin.py:31-35`, `nanoastra/agent.py:41-49`).
Closed-loop turns are capped at 150 and paused turns at 45
(`agent.py:20`); the robot-time limit is `step_limit × 0.06 s`
(`agent.py:21,63`). The streaming and blocking results feed a hard-coded latency
model measured on H20 (`nanoastra/streaming.py:36-43`), so the README's claim
that they "do not depend on your hardware" is literally true: they do not
measure the local hardware. (A)

**Protocol details that matter.** The RoboTwin expert solves a seed immediately
before the policy runs on it (`env.py:214-228`), instructions come from the
unseen set, seeds are fixed (20 per task in `seeds/*.json`), and success is
RoboTwin's own `check_success` (`env.py:340-346`). Motions that end more than
1.5 cm or 8° from the commanded target are reported to the model as failures
(`env.py:106,530-554`). This is a carefully instrumented simulation loop, not a
naive script; the harness quality is the strongest part of the release. (A)

**Observation instrumentation.** The overview camera gets a supersampled
transparent overlay with per-arm grasp rings, dashed x/y lines, a z line with
5 cm ticks, coordinate labels and a corner legend (`overlay.py:1-20`); all
images are contrast-stretched, and the wrist-camera URDF mount is patched in a
temporary embodiment copy so the wrist views see past the fingers
(`env.py:96-132`). The state line includes measured and commanded gripper
opening. All of this is simulator-side instrumentation; a real deployment must
recreate it with calibrated TF and a bus read, not a cached command. (A for the
code; C for the transfer cost.)

**Release completeness.** `requirements.txt` lists simulator-side packages only
(`numpy`, `pillow>=10.1`, `pyyaml`, `transforms3d`, `imageio[ffmpeg]`); the model
environment is a separate vLLM install, pinned only in the README
(`vllm==0.27.1`). Tests cover the parser, step execution, streaming timing and
overlay geometry (13 test functions); nothing covers the simulator integration or
the model. Static reading only; nothing was executed. (A)

**Weights and licences.** MIT for code; Apache-2.0 for weights; base model
Qwen3.5-9B; four safetensors shards totaling 18,819,721,120 bytes; 129 downloads
and 5 likes at access. The model card repeats the training and benchmark claims
and gives the reply format; it adds no independent evaluation. (A)

**Issues.** #1 is a Hugging Face open-source team request to verify Papers with
Code metadata, not a review. #2 asks whether the data will be released. #3 asks
for the π0.5 and LingBot-VA adapters and normalization details. All three are
open with zero comments, i.e. the release has no maintainer response yet. (A)

## 07. Comparative Analysis

| System | Policy interface | Training regime | Evidence | Real robot | Release | Fit to our cell |
|---|---|---|---|---|---|---|
| **nanoAstra** | VLM text → JSON semantic steps; cm/deg primitives | 5,310.5 h, 818K episodes, 56 H20, full FT of 9B | RoboTwin 2.0 zero-shot: 17.8% paused, 11.2/12.9% closed-loop; RoboDojo 4.75% | None | Code MIT, weights Apache-2.0, no training code/data | Interface mappable; model not trainable or servable at our scale |
| **LingBot-VLA 2.0** | VLA, 6B weights (per local record) | RoboTwin post-training on 50 tasks | 93.52% clean / 92.80% randomized **after** post-training; 10.8% zero-shot in nanoAstra's table | Per local record, benchmark-centric | Weights and recipe partially available | Prior report assessed the SST recipe; post-training needs RoboTwin data |
| **π0.5** | VLA baseline (not reviewed here) | Public VLA | 1.4% zero-shot in nanoAstra's table; provenance questioned in issue #3 | Not assessed | Public checkpoint | Not a candidate for 51 episodes |
| **SmolVLA (M2)** | Small VLA policy, 50-step action chunk | 51 episodes / 25,541 frames; 1,000 updates | Offline joint MAE/RMSE; no closed-loop success yet | Planned M3 | In-repo training plane | Current plan |
| **Contact Harness** | Frozen VLM + hand-written skills + force clipping | No task demos; no fine-tune | 90.7% on Rokae not reproducible from release; Franka path released | Yes (Franka) | Harness code | Different architecture; prior report |

**What is comparable.** Only nanoAstra and its listed baselines share the
author-run RoboTwin zero-shot protocol; even there, the baselines' adaptation
details are unpublished and questioned (issue #3). nanoAstra's 17.8% is **not**
comparable with LingBot-VLA's 93.5%, which is measured after RoboTwin
post-training; the local LingBot record documents that distinction. Our M2
numbers are offline joint errors and cannot be compared with any success rate.

**What the comparison shows.** nanoAstra's measurable advantage is over an
untuned Qwen3.5-9B of the same size (17.8% versus 3.2%/8.2%), not over a
fine-tuned task policy. For a fixed cell with 51 episodes, the cheapest credible
baseline remains the M2 SmolVLA policy, and the cheapest zero-fine-tune
alternative is the Contact Harness-style skill layer — both already assessed
here. nanoAstra adds a third design option (VLM-native semantic steps) whose
value for us is the interface, not the checkpoint.

## 08. Critical Findings

1. **The headline number uses the paused protocol.** 17.8% is measured with the
   simulator frozen during inference; closed-loop is 11.2% (blocking) and 12.9%
   (streaming). (A) Reporting the paused number as *the* zero-shot result
   overstates closed-loop capability by roughly 38% relative. (C, arithmetic.)
2. **The closed-loop numbers are a latency simulation, not measured inference.**
   Token-arrival times come from `Latency(first_token_s=0.162,
   per_prompt_token_s=0.000089, per_output_token_s=0.00645)`, documented as an
   H20 running vLLM (`streaming.py:36-43`). The README says so explicitly. On an
   RTX 4090 the paper's own Table 2 gives I/M = 1.36 > 1, i.e. inference is
   slower than the motion; the 6.9% idle-time result is H20-specific. (A)
3. **No real-robot experiment exists.** Training is on real data, evaluation is
   entirely RoboTwin 2.0 and RoboDojo; the project page shows simulation replays
   only. (A)
4. **Neither named contribution is isolated.** There is no semantic-vs-dense or
   CP-SFT-vs-SFT ablation; the evidence is a comparison with an untuned base
   model. (A)
5. **Baseline provenance is unresolved.** The paper does not say how π0.5,
   LingBot-VA, DreamZero or LingBot-VLA-2.0 were adapted; issue #3 asks for the
   checkpoints, normalization and adapters, with no reply. (A)
6. **Training is not reproducible.** No training code, no data release, issue #2
   unanswered. The release supports evaluation of the published checkpoint, not
   reproduction of the recipe. (A)
7. **The policy depends on simulator-privileged observations.** Exact grasp-point
   coordinates, approach/finger axes, measured gripper opening, drawn coordinate
   guides and a patched wrist-camera mount. A real robot must supply all of this
   from calibration and bus reads. (A for the code; C for the cost.)
8. **The statistical base is thin for the streaming claim.** 5 runs/task; a
   1.7-point difference is about four episodes; no confidence intervals. The
   robust streaming result is the idle-time accounting, which follows from the
   latency model by construction. (C)
9. **The dataset is external and heterogeneous.** ABC-130K, AgiBot, HiFi-UMI,
   HY-UMI; no Piper-class arm is named, and our cell's camera layout, gripper and
   task distribution are absent. Zero-shot transfer to Piper is unmeasured. (A
   for the corpora; C for the transfer.)
10. **What would change the conclusion:** an independent replication of the
    paused and closed-loop numbers; a real-robot evaluation; release of training
    code and data; or an ablation showing semantic steps beat dense actions at
    equal data. None exists at access.

## 09. Engineering Applicability

**Direct model adoption: rejected.** Training needs 5,310.5 h of data (our
accepted set is ≈0.24 h of frames, a ≈2×10⁴× gap) and one epoch on 56 H20s
(order 10²⁰ FLOPs; roughly a day on 56 H20s, roughly two months on one RTX 4090
at 40% MFU — C, arithmetic). Inference in bf16 needs 18.8 GB; the operator
laptop's RTX 3060 has at most 12 GB, so bf16 does not fit. The AGX Orin 64 GB has
already run a Qwen3-VL-8B + SAM 3 stack through llama.cpp in this workspace
([report](20261126-agx-orin-sam3-qwen-deployment.md)), so a quantized 9B is
plausible there, but the paper's serving path (vLLM) is not supported on Jetson
and the model was not trained on our data; serving is not the binding
constraint — training and domain are.

**Interface borrowing: the useful part.** The schema is small and legible:
per-arm command lists, additive moves on x/y/z, rotations about roll/pitch/yaw,
gripper opening in [0,1], pointing presets, home and wait; one JSON object with
`progress` and `steps`; a `"done"` stop request; parse errors are reported back
to the model instead of crashing. For Piper X (6-DoF + parallel jaw) a
single-arm subset is enough. Mapping it into the ecosystem would require:

- a Cartesian primitive → validated joint trajectory layer (our gateway executes
  joint trajectories under an operator lease; it does not accept cm/deg moves);
- state truth from a bus read (`GetBusServoState`), not the vendor
  `/joint_states` command cache — the same rule the M2 dataset already enforces;
- workspace calibration and a fixed-cell overlay equivalent to nanoAstra's
  guides, if the model is to see coordinates;
- safety gating: the model's `"done"` is a stop *request*, not a success claim
  (`steps.py:27-28`), and primitive execution still passes the system lease,
  limits and stop latch.

**Protocol borrowing: also useful.** Report paused, blocking and streaming
separately; never present a paused number as closed-loop. Measure idle time and
steps-in-flight, not only success. Keep fixed seeds, per-episode traces and a
resumable artifact layout. Our benchmark harness can adopt this vocabulary for
simulation and replay, provided simulated latency is labelled as simulated.

**Cost and rollback.** The offline MVE below costs days and changes no runtime
code. A full path (state calibration, Cartesian layer, 9B serving, data
collection at nanoAstra scale) costs months and a GPU host, with no evidence yet
that the interface beats the M2 plan on our tasks. Rollback is trivial because
nothing is adopted.

## 10. Recommended Approach

**Recommended: track, borrow, do not adopt.** Keep nanoAstra as a design
reference for a semantic intent/annotation format and for closed-loop protocol
discipline. Do not reproduce the training, do not make it a dependency, and do
not change the frozen M2 plan or its evaluation protocol.

**Alternatives considered.**

- *Prompt-only base Qwen3.5-9B with nanoAstra's system prompt on our frames*
  (MVE-1 below): cheap to try once a 9B host exists; tests whether the interface
  is usable without the 5,310 h fine-tune. Blocked today (no 9B serving host
  verified for this model).
- *Frozen VLM + hand-written skills* (Contact Harness route): already assessed
  in this repository; a different architecture with its own release gaps.
- *Full nanoAstra fine-tune*: rejected — data and compute are two to four orders
  of magnitude beyond the program, and the base model is not Piper-domain.

**Rejected outright.** Citing 17.8% as deployable evidence; porting the paused
protocol to a hardware claim; adopting the dual-arm schema verbatim; treating the
issue threads as peer review.

## 11. Experimental Design

**MVE-0 — semantic-primitive expressiveness audit (pre-registered, not run).**
Full design in
[`experiments/20261130-nanoastra-primitive-audit/design.md`](../experiments/20261130-nanoastra-primitive-audit/design.md).

- Hypothesis: the nanoAstra primitive grammar (single-arm subset plus the
  existing point/home/wait) can represent the measured Piper X end-effector
  trajectories of the frozen 51-episode dataset within the harness's own
  reach tolerance (1.5 cm, 8°), with no more than 2× the human segment count.
- Baseline: raw replay of the measured trajectory (exact by construction) and a
  fixed-window linear fit (upper bound on segment count).
- Environment: offline CPU, read-only dataset
  `own-real-piper_x-20261129-000004`, no ROS, no motion.
- Metrics: representability rate; endpoint position/orientation reconstruction
  error; segment-count ratio; task-phase coverage; annotation time.
- Acceptance: ≥95% of episodes representable; median error ≤1.5 cm and ≤8°;
  ≤2× segments; every labelled phase covered.
- Failure: >10% of episodes exceed tolerance, or a required phase (e.g. a
  continuous pour or a compliant insertion) has no primitive.
- Logging: design, per-episode JSON and `result.md`; rollback: none (read-only).

**MVE-1 — prompt-only interface probe (designed, blocked).** Serve a base
Qwen3.5-9B with nanoAstra's system prompt on 100 fixed frames from the same
dataset; measure JSON parse validity and step-type agreement with human
annotations. Blocked on a verified 9B serving host; the 6/12 GB laptop GPU is
not one. No motion in any case.

Neither MVE has been run. No hardware, simulator or model inference was used for
this report.

## 12. Limitations & Uncertainties

- **Read scope.** The paper was read from the HTML v1, not the PDF; the HTML
  ends at Conclusion and References, so no appendix was seen. No training data,
  training code or baseline adapters exist to inspect. Hugging Face was reached
  only through a mirror.
- **No independent evidence.** All success rates are the authors' self-report.
  No third-party replication, real-robot demo or peer review was found at
  access; the repository's own issues are unanswered.
- **Protocol uncertainty.** The paused/blocking/streaming distinction is clear
  from the code, but the paper's text does not foreground it; the exact episode
  counts behind the reported percentages are inferred from README run counts,
  not enumerated. The 17.8% figure's seed-to-seed variance is unpublished.
- **Baseline uncertainty.** Issue #3's questions (checkpoints, action-space
  mapping, normalization, chunking) are the right ones and remain unanswered;
  the baseline numbers cannot be treated as independently verified.
- **Transfer uncertainty.** No Piper-class embodiment is in the training corpora.
  Whether semantic primitives transfer to a single 6-DoF arm with a parallel jaw
  in a fixed cell is unmeasured; MVE-0 only tests representability, not policy
  quality.
- **Serving uncertainty.** Quantized 9B serving on the AGX Orin is plausible from
  prior workspace evidence (Qwen3-VL-8B via llama.cpp) but unverified for
  Qwen3.5-9B, and the vLLM serving stack the paper uses does not support Jetson.
- **What would close the gaps:** a 9B host and RoboTwin assets for MVE-1; the
  Orin dataset for MVE-0; released training code/data; an independent
  replication; a real-robot result.

## 13. References

Primary sources:

- Guo, M.-H. et al. *A Glimpse of Training VLMs as Foundation Models for Robotic
  Manipulation.* arXiv:2611.29338 v1, 2026-11-22, cs.RO.
  <https://arxiv.org/abs/2611.29338> · <https://arxiv.org/html/2611.29338v1>
- `Hugo-AGI/nanoAstra`, `main` `5a99fb76664c51df95843fda4fa6cbd69e7edc12`
  (2026-11-25). <https://github.com/Hugo-AGI/nanoAstra>. Key files:
  `nanoastra/prompt.py`, `steps.py`, `agent.py`, `streaming.py`, `client.py`,
  `robotwin/env.py`, `overlay.py`, `scripts/eval_robotwin.py`,
  `scripts/summarize.py`, `scripts/serve.sh`, `README.md`.
- `Hugo-AGI/nanoAstra` weights, `sha` `355ab76f3705fc9f3304cd64668662c8a0d6590f`,
  Apache-2.0. <https://huggingface.co/Hugo-AGI/nanoAstra> (metadata via
  <https://hf-mirror.com/Hugo-AGI/nanoAstra>).
- Project page: <https://nanoastra.github.io>.
- Issues: [#1](https://github.com/Hugo-AGI/nanoAstra/issues/1),
  [#2](https://github.com/Hugo-AGI/nanoAstra/issues/2),
  [#3](https://github.com/Hugo-AGI/nanoAstra/issues/3).
- RoboTwin 2.0 submodule `RoboTwin-Platform/RoboTwin` at
  `96c1feab536306b50c26af200044fcdf126e8904`.

Local records and context:

- Source record: [`references/manipulation/nanoastra.md`](../references/manipulation/nanoastra.md).
- LingBot-VLA 2.0: [`references/manipulation/lingbot-vla-v2.md`](../references/manipulation/lingbot-vla-v2.md)
  and [report](20261125-lingbot-vla-sst-foreground-prompting.md).
- RoboTwin 2.0: [`references/datasets-benchmarks/robotwin-2.md`](../references/datasets-benchmarks/robotwin-2.md).
- Contact Harness: [report](20261128-contact-harness.md).
- AGX Orin Qwen/SAM 3 deployment: [report](20261126-agx-orin-sam3-qwen-deployment.md).
- Current M2 plan: `jcheng-learning/configs/m2/piper-x-own-real-v1.yaml`,
  `jcheng-learning/docs/m2/EVAL.md`, `jcheng-learning/docs/ARCHITECTURE.md`.

---

Evidence grades: **S** reproduced on this system · **A** direct primary source or
code · **B** credible indirect evidence · **C** inference from existing evidence ·
**D** unverified hypothesis.
