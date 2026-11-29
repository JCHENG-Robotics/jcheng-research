# SmolVLA TensorRT on AGX Orin: fp16 attention/RoPE, 5-step denoising, and engine splitting

> Report status: **draft**. Date: 2026-11-29.
> Author: ZCode research agent. Reviewer: pending.
> Decision this informs: which TensorRT engine to use as the Orin default for the
> SmolVLA base policy, whether to accept 5-step denoising, and whether to invest
> in split prefix/step engines with per-step CUDA graphs.
> Research boundary: one Jetson AGX Orin (L4T R39.2.2, TensorRT 11.4.1.31), the
> `lerobot/smolvla_base` checkpoint and the local LeRobot dataset, two real frames,
> no robot motion and no task-success evaluation. Build times reuse a timing cache
> and are not comparable across runs. The second fixture's `eager_actions` was
> saved from an fp16 cast model, not from the bf16 production model.

## 01. Executive Summary

**Adopt the fp16 attention/RoPE 10-step engine as the Orin default candidate.**
It runs at **p50 99.41 ms (10.06 Hz)**, down from **105.43–105.62 ms (9.47–9.48 Hz)**
for the previous engine — a **5.9%** reduction — with no measurable accuracy loss:
`max_abs` 0.00614 / 0.00276 against the same-graph eager reference across two
fixtures, and 0.01059 against the production bf16 eager on the fixture that has a
true bf16 reference. (S for latency and numeric deltas; A for the code facts that
explain them.)

**The fp32 upcasts were in lerobot's custom attention and RoPE, not in PyTorch
SDPA.** The old graph had 271 fp32 MatMuls, 175 fp32 Softmaxes and 3,230 Casts;
the text/expert attention explicitly casts q, k and the QK^T scores to float32,
`apply_rope` rotates in float32, and the vision encoder's SDPA math fallback
computes a 3×12×1024×1024 softmax in float32 with `nan_to_num`. The fp16 variant
removes the fp32 attention islands: all 1,508 MatMuls in the new ONNX graph are
fp16 and no Softmax node remains (the exporter decomposes fp16 softmax into
max/exp/sum). (A for the graph census; S for the engine result.)

**5-step denoising is a policy change, not a precision knob.** The separate
5-step engine reaches **82.93 / 82.80 ms (12.06 / 12.08 Hz)**, but its actions
differ from the 10-step engine by `max_abs` **0.132 / 0.122** and mean
**9.20e-3 / 8.84e-3**; the same-weight eager 5-vs-10 comparison is `max_abs`
**0.1365 / 0.1199**, mean **9.37e-3 / 8.85e-3** (5.4% / 10.7% relative). That is
10–20× the fp16 precision error. The owner elected **build and measure, do not
replace the default**; the 10-step engine remains the default. (S for the
numbers; C for the interpretation that the difference is behaviorally material —
no task-success data.)

**Split prefix/step engines with per-step CUDA graphs should not be built.**
Whole-engine CUDA graph replay measures 99.4231 ms (mean) versus 99.4095 ms
(p50) without a graph in the zero-copy benchmark — a **0.0%** difference. The
launch overhead is already hidden, and SmolVLA re-encodes new images every chunk,
so there is no prefix KV cache to reuse. (S.)

The main risk is scope: this is a 6-DoF base policy benchmarked on an Orin. It is
not a PiPER controller and none of these numbers is a robot-task result.

## 02. Research Questions

1. Does removing the fp32 upcast from attention and RoPE produce a faster
   TensorRT engine without a material accuracy regression?
2. If a 5-step engine is built, how large is the action change relative to the
   fp16 precision error, and does that justify changing the default?
3. Does splitting the graph into prefix and denoise-step engines, then capturing
   the 10 identical steps in a CUDA graph, beat the current whole-graph engine?
4. Which remaining fp32 work is worth removing after (1)?

Constraints: one Orin, TensorRT 11.4.1 strong typing (precision comes from the
ONNX dtypes; `trtexec` has no `--fp16` flag), fixed 512×512×3 camera inputs,
`chunk_size=50`, `num_steps=10` unless stated, no robot motion.

## 03. Current System Analysis

The existing pipeline exports the entire `sample_actions` call — vision encoder,
language prefill, KV cache construction and the 10-step Euler loop — as one ONNX
graph, then builds one TensorRT engine:

1. `torch.onnx.export(..., dynamo=True, optimize=False, opset_version=20)`;
2. ORT `ORT_ENABLE_BASIC` constant folding (TensorRT cannot fold the `ReduceMean`
   axes that arrive through a constant subgraph);
3. `SplitToSequence` + `SequenceAt` (torch tuple-split lowering) rewritten to
   `Slice` (TensorRT 11 has no sequence operators);
4. `trtexec --skipInference` with a timing cache and an 8 GB workspace.

Measured baseline on the host: old engine p50 **105.53 ms** (fixture 1) and
**105.34 ms** (fixture 2); eager fp16 1,063.9 ms/chunk, eager bf16 ~575 ms and
torch.compile ~163.5 ms from the preceding export work. Engine size 839 MB.

The model is `lerobot/smolvla_base` (lerobot 0.7.1, transformers 5.22.2): mixed
bf16 parameters plus fp32 `state_proj` / `action_*` heads, `num_steps=10`,
`chunk_size=50`, 3 cameras at 512×512, 16 VLM + 16 expert layers,
`attention_mode=cross_attn`, a 241-token prefix (3×64 vision + 48 language + 1
state) and a 16-layer `[1,5,241,64]` KV cache.

## 04. Research Methodology

- Static reading of the installed lerobot 0.7.1, transformers 5.22.2 and PyTorch
  2.15 code paths; no upstream patch was applied to the root-owned install.
- ONNX dtype propagation over the 17,512-node old graph (`graph_dtypes2.py`) plus
  producer-chain tracing for the fp32 MatMuls (`trace_chain.py`), to attribute
  each fp32 island to a code location.
- Controlled A/B on one host: same two real frames, same pre/post processors,
  same noise, same export/fold/rewrite/build flags, same 50-iteration zero-copy
  benchmark (`trt_bench.py`), same timing-cache directory.
- Eager A/B for the 5-step comparison with identical weights, so the step count is
  the only variable.
- CUDA-graph comparison: trtexec (graph enabled by default) versus the zero-copy
  Python runner (no graph) on the same engine.
- Literature scope was deliberately narrow: the model card, the installed code
  and the TensorRT/ONNX version notes. No paper result is replicated here.

## 05. Literature Review

SmolVLA is a flow-matching VLA policy; the base checkpoint is trained with a
10-step Euler denoiser and a 50-action chunk. The model card and the lerobot
implementation are the primary sources for the architecture and the defaults
used here; this report does not re-evaluate the paper's manipulation results.
(Refs 1–2.)

TensorRT 11 uses **strongly typed** networks: the engine precision follows the
ONNX tensor types, and `trtexec` no longer exposes `--fp16/--bf16`. The practical
consequence is that the precision of every operator must be decided at export
time, which is why this work patches the PyTorch forward rather than adding a
build flag. (A; Ref. 3.)

ONNX opset 20 was used throughout. The exporter's fp16 softmax decomposition
(`ReduceMax → Sub → Exp → ReduceSum → Div`) is pattern-matched by TensorRT into
fused kernels; the old fp32 `Softmax` nodes were not. (A for the graph; C for the
fusion mechanism.)

## 06. Repository Investigation

All paths are in `/opt/jcheng/lerobot/src/lerobot/policies/smolvla/` at lerobot
0.7.1 (the install is not a git checkout, so no SHA is available; version pinned
by the conda environment).

- `smolvlm_with_expert.py`, `apply_rope` (~L39–65): converts the whole tensor to
  `float32`, computes sin/cos in float32, rotates, then casts back. This is the
  RoPE upcast.
- `smolvlm_with_expert.py`, `SmolVLMWithExpertModel.__init__` (~L126–140):
  replaces the expert cross-attention `k_proj`/`v_proj` with new `nn.Linear`
  layers **after** the bf16 VLM is loaded. Those 16 parameters (layers 1, 3, …,
  15) are fp32 storage holding bf16 checkpoint values; the fp16 export only
  converted bf16 parameters and therefore missed them.
- `smolvlm_with_expert.py`, `eager_attention_forward` (~L528–585): explicit
  `q.float()`, `k.float()`, then `att_weights.float()` after a float32 QK^T. This
  is the direct source of the 271 fp32 MatMuls and 175 fp32 Softmaxes.
- `modeling_smolvla.py` (~L771, L794, L861): the action/state heads and the
  flow-matching arithmetic stay fp32 by design; they were not changed.
- transformers 5.22.2 `LlamaRMSNorm`: fp32 variance and reciprocal-square-root;
  361 `ReduceMean`, 397 `Sqrt` and 1,633 fp32 `Mul` nodes in the old graph.
- transformers 5.22.2 `SmolVLMVisionAttention`: dispatches to the SDPA math
  fallback, which computes the 3×12×1024×1024 softmax in float32 and applies
  `nan_to_num`; in the profile this is the 34 masked-softmax layers plus 36 fused
  SDPA layers, 57.3 ms of summed layer time.

A first patched run failed with `RuntimeError: expected scalar type Half but
found Float` at `fp16_attn_patch.py:71` — q was fp16 and the cross-attn k was
fp32 from the rebuilt projection. `cast_model_fp16()` now converts every
parameter except the five fp32 action/state modules; the 16 k/v projections are
bf16→fp16 and therefore lossless. (A.)

ONNX census, old graph: 17,512 nodes; 1,508 MatMul (1,237 fp16 / 271 fp32); 175
Softmax, all float32; 3,230 Cast (1,117 fp16→fp32, 962 fp32→fp16). New graph:
17,341 nodes; 1,508 MatMul, all fp16; 0 Softmax; 542 Slice nodes after the
sequence rewrite. (S/A.)

## 07. Comparative Analysis

| Engine | p50 fixture 1 / 2 | Rate | vs same-graph eager | vs 10-step eager reference |
|---|---:|---:|---:|---:|
| Old fp16, 10 steps | 105.61 / 105.43 ms | 9.47 / 9.48 Hz | 0.00599 / 0.00511 | 0.01026 (f1 bf16) / 0.00511 (f2 fp16) |
| **fp16 attention/RoPE, 10 steps** | **99.41 / 99.41 ms** | **10.06 Hz** | 0.00614 / 0.00276 | 0.01059 (f1 bf16) / 0.00303 (f2 fp16) |
| fp16 attention, 5 steps | 82.93 / 82.80 ms | 12.06 / 12.08 Hz | 0.00646 / 0.00358 | 0.13222 (f1 bf16) / 0.12175 (f2 fp16) |

All rows use the same benchmark script and zero-copy binding. The `max_abs` values
compare the engine output with the eager output of the same graph and weights;
they are not a bf16-vs-fp32 ranking. The second fixture's reference was saved
from an fp16-cast model, so its "10-step" column is an fp16 comparison, not a bf16
one; the first fixture's `fixture.pt` came from the production bf16 model and is
the bf16 evidence. Both fixtures are finite.

Per-layer profile (summed layer time per iteration; the engine runs 7 auxiliary
streams, so the wall time is roughly half the sum):

| Group | Old | New |
|---|---:|---:|
| fp32 masked softmax + fused SDPA + decomposed softmax | 60.9 ms | 31.1 ms (all fp16 softmax) |
| MatMul | 47.4 ms | 66.3 ms |
| RMSNorm (fp32) | 3.73 ms | 3.90 ms |
| Total | 207.4 ms | 198.7 ms |

The fused SDPA layers in the old engine are materialised as explicit fp16
MatMuls in the new one, which is why MatMul rises while the attention/softmax
group falls; the net is −10.9 ms of summed time and −6.2 ms of wall time. The
full classifier and graph-position buckets are in
`experiments/20261129-smolvla-trt/data/profile_summary.md`.

## 08. Critical Findings

1. **The fp32 islands are in model code, not in the SDPA API.** A generic
   "use SDPA / trust TF32" change would not have removed them. The explicit
   `float()` calls and the custom RoPE are the causes. (A.)
2. **The expert k/v projections are a silent precision trap.** They are fp32
   storage with bf16 values; leaving them alone makes half of the expert QK^T
   fp32 and raises a dtype error as soon as the q-side upcast is removed. The
   lossless fix is to include them in the fp16 cast. (A.)
3. **The vision encoder's SDPA math fallback is the largest single fp32 group**
   in the old graph (57.3 ms of summed layer time). Replacing it with an fp16
   matmul/softmax path accounts for most of the 6.2 ms wall-time gain. (S.)
4. **5 steps changes the policy, not just the latency.** `max_abs` 0.12–0.14 and
   mean ~9e-3 are 10–20× the fp16 error; a real-robot acceptance test is required
   before any default change. (S for the action delta; C for the behavior
   implication; D for task success.)
5. **CUDA graphs are already priced in.** Whole-graph graph replay is 99.4231 ms
   versus 99.4095 ms without a graph. Per-step graphs cannot recover a cost that
   is not being paid. (S.)
6. **The remaining fp32 RMSNorm is small.** 3.90 ms of summed layer time, about
   1–2 ms wall; removing it would sacrifice a stability guard for little gain.
   (S/C.)
7. **The 5-step engine is not a linear 2× step saving** because the prefix and
   fixed work dominate: 99.41 → 82.93 ms is 16.5 ms, i.e. ~3.3 ms per removed
   step, not the ~5 ms/step seen in the serial profile. (S.)
8. **The engine is environment-specific.** 798 MB, TensorRT 11.4.1, sm_87, and a
   timing cache; it must be rebuilt for another TRT version or GPU. (A.)

What would change the conclusion: a lerobot release that fixes the dtype casts
(no patch needed), a TensorRT version that fuses the masked attention pattern
better, or a real-robot A/B showing that 5-step actions are acceptable.

## 09. Engineering Applicability

- **Default engine**: `engines/smolvla_full_fp16_attn.engine`, 99.41 ms,
  10.06 Hz, same 7-input/1-output signature as the old engine. Drop-in for the
  existing runner; no client change.
- **Control cadence**: the policy emits a 50-action chunk. At 25 Hz that is 2 s of
  motion per chunk, and 10.06 Hz means a new chunk every ~99 ms — the arm keeps
  executing the previous chunk between replans. The gain is replanning latency
  and GPU headroom, not a higher control-loop rate. (A for config; C for the
  deployment interpretation.)
- **Memory**: the engine is 798 MB; deserialisation measured ~0.5 s. The runner
  keeps inputs and outputs on the GPU and binds `data_ptr`s, so there is no H2D
  per call.
- **Rollback**: the old engine and refs remain; the new engine is a separate
  file. The attention patch is env-gated (`SMOLVLA_FP16_ATTN=1`) and lives in the
  export process, so `/opt/jcheng/lerobot` (root-owned) is untouched. Deleting the
  `*_attn*.engine` files returns the system to 105.5 ms.
- **Reproducibility**: keep the ORT fold and the `SplitToSequence → Slice`
  rewrite; TensorRT 11 still rejects the sequence ops and the unfolded
  `ReduceMean` axes. The timing cache explains the 254 s → 160 s → 74 s build
  times; do not read them as model differences.
- **Scope**: the base policy is 6-DoF. Its actions cannot be sent to the 5-DoF
  PiPER; this engine is a runtime/latency artifact, not a robot controller.

## 10. Recommended Approach

**Recommended**

1. Make the fp16 attention/RoPE 10-step engine the Orin default for this
   checkpoint; keep the old engine as the rollback.
2. Keep the 5-step engine as a separate, clearly labelled evaluation artifact.
   Only promote it after a real-robot A/B (same task, same seeds, success and
   smoothness metrics) accepts the action change.
3. Do not build split prefix/step engines or per-step CUDA graphs.

**Rejected, with reasons**

- Further fp32 removal (RMSNorm): ~1–2 ms wall for a stability guard.
- Split engines: 0.0% measured gain and no prefix reuse; adds a KV-cache copy.
- Treating the second fixture's `eager_actions` as bf16: it is fp16-cast, so it
  cannot support a bf16 accuracy claim.

**Next candidates, in order**

1. A bf16 engine (export a bf16 graph; TensorRT supports bf16) — compare latency
   and accuracy against the fp16 engine; no code change.
2. Vision input reduction (fewer cameras / lower resolution) — the prefix
   dominates the remaining 83 ms; this is the only lever with a large expected
   effect, and it is a policy-input change that needs its own evaluation.
3. Prefix KV cache reuse only if a deployment path reuses frames across chunks.

## 11. Experimental Design

The pre-run design, acceptance criteria, failure criteria, logging and rollback
are in [`experiments/20261129-smolvla-trt/design.md`](../experiments/20261129-smolvla-trt/design.md);
the measured results, per-MVE tables and artifact list are in
[`result.md`](../experiments/20261129-smolvla-trt/result.md). All four MVEs
(dtype census, fp16 attention engine, 5-step engine, CUDA-graph comparison) were
run on 2026-11-29. The design is recorded retrospectively for the code-level
investigation; the build/benchmark parameters were fixed before each build.

## 12. Limitations & Uncertainties

- **No robot result.** The base policy is 6-DoF; PiPER is 5-DoF. No task success,
  no grasp success, no closed-loop run. This report says nothing about whether
  the policy is good — only how fast it runs and how far its actions move.
- **Two frames.** Two frames from one local dataset and one instruction variant
  each. The numeric deltas are consistent across them, but this is not a
  distribution-level accuracy study.
- **Fixture 2 reference.** Its `eager_actions` came from the fp16-cast model, not
  bf16; only fixture 1 supports the bf16 `max_abs` 0.01059.
- **No task metric for 5 steps.** The action delta (0.12–0.14 max) is large, but
  whether it hurts a task is unknown; that requires a robot or simulator
  evaluation.
- **Version-specific.** TensorRT 11.4.1, L4T R39.2.2, sm_87, lerobot 0.7.1,
  transformers 5.22.2. The engine does not transfer across TRT/GPU versions.
- **Power mode unset.** `nvpmodel` reports "power mode is not set"; the host was
  otherwise idle. Latency may shift under a different power profile.
- **No long soak.** 50 iterations per engine; no multi-hour thermal or memory
  test. Engine load time and RSS were not profiled over time.
- **Build times reuse a timing cache** and are not a clean measure of the graph.

## 13. References

1. LeRobot, `lerobot/smolvla_base` model card — https://huggingface.co/lerobot/smolvla_base
   (accessed 2026-11-29); local implementation lerobot 0.7.1 at
   `/opt/jcheng/lerobot/src/lerobot/policies/smolvla/`.
2. Hugging Face Transformers 5.22.2 — `LlamaRMSNorm`, `SmolVLMVisionAttention`,
   `ALL_ATTENTION_FUNCTIONS`/SDPA integration (installed package, accessed
   2026-11-29).
3. NVIDIA TensorRT 11.4.1.31 — strongly typed networks and `trtexec` options
   (installed `/usr/bin/trtexec --help`, accessed 2026-11-29).
4. PyTorch 2.15.0+cu132 — `torch.onnx.export` dynamo path, opset 20 (installed
   package, accessed 2026-11-29).
5. ONNX Runtime — `ORT_ENABLE_BASIC` constant folding (used by
   `scripts/ort_fold.py`; version from `~/smolvla-trt/pylibs`).

Evidence grades: **S** reproduced on this system · **A** direct primary source or
code · **B** credible indirect evidence · **C** inference from existing evidence ·
**D** unverified hypothesis.
