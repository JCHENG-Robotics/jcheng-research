# 实验结果 — SmolVLA fp16 attention/RoPE 与 5 步去噪（Orin）

- **日期**：2026-11-29
- **状态**：MVE-1/2/3/4 **全部运行（S）**；设计与判据见 [design.md](design.md)
- **主机**：Jetson AGX Orin 64GB，`ckw@192.168.10.101`，L4T R39.2.2，
  TensorRT 11.4.1.31，Python 3.12，torch 2.15.0+cu132，transformers 5.22.2，
  lerobot 0.7.1
- **相关报告**：[SmolVLA TensorRT fp16 attention](../../reports/20261129-smolvla-trt-fp16-attention.md)
- **产物目录（Orin，不入库）**：`~/smolvla-trt/{onnx,engines,fixtures,logs,pylibs}`

## 结论摘要

| 引擎 | p50（fixture1 / 2） | 速率 | vs 10 步 eager 参考（max_abs；f1=生产 bf16，f2=旧 fp16） |
|---|---:|---:|---:|
| 旧 fp16（10 步） | 105.61 / 105.43 ms | 9.47 / 9.48 Hz | 0.01026 / 0.00511 |
| **fp16 attention/RoPE（10 步）** | **99.41 / 99.41 ms** | **10.06 Hz** | **0.01059 / 0.00303** |
| fp16 attention、5 步（只建不换） | 82.93 / 82.80 ms | 12.06 / 12.08 Hz | 0.13222 / 0.12175 |

- **H1 接受**：10 步新引擎比旧引擎快 **6.2 ms（5.9%）**，同图 eager 误差 0.00614 /
  0.00276、生产 bf16 误差 ≤0.011，两 fixture 均有限值。
- **H2 成立但未设为默认**：5 步再省 16.5 ms（12.06 Hz），但相对 10 步的动作偏差
  `max_abs` 0.1365 / 0.1199、mean 0.00937 / 0.00885（相对 5.4% / 10.7%），是 fp16
  精度误差的 10–20 倍。按 owner 要求只构建、不替换 10 步默认。
- **H3 拒绝**：整图 CUDA graph 99.42 ms vs 不开 graph 99.41 ms，**0 收益**；拆
  prefix/step 引擎没有可复用 prefix 的场景（每 chunk 都是新图像），不建议投入。

---

## MVE-1 — 旧图的 fp32 岛屿普查（S/A）

对象：`onnx/smolvla_full_fp16_fix.onnx`（17512 节点，旧 fp16 图）。用
`scripts/graph_dtypes2.py` 做拓扑 dtype 传播，并用 `scripts/trace_chain.py` 追生产者链。

| 项 | 数量 | 说明 |
|---|---:|---|
| MatMul | 1508 | **1237 fp16 / 271 fp32** |
| Softmax | 175 | **175/175 输入为 FLOAT**（10 步 expert 160 + prefix 16，少 1 个被优化） |
| Cast | 3230 | 1117 次 fp16→fp32、962 次 fp32→fp16 |
| ReduceMean / Sqrt / Mul(fp32) | 361 / 397 / 1633 | LlamaRMSNorm 的 fp32 upcast（`x.float()`） |
| Cos / Sin | 3 / 3 | RoPE 的 fp32 三角函数（图级 CSE 后只剩 3 个） |

**代码根因**（`/opt/jcheng/lerobot/src/lerobot/policies/smolvla/smolvlm_with_expert.py`，lerobot 0.7.1）：

1. `eager_attention_forward` 在 QK^T 前显式 `query_states.float()`/`key_states.float()`，
   QK^T 后再 `att_weights.float()`；注释写明“upcasted to float32 to match the original
   eager implementation”。这是 271 个 fp32 MatMul 和 175 个 fp32 Softmax 的直接来源。
2. `apply_rope` 把整个旋转张量 `x` 转 fp32，sin/cos 也在 fp32 上算，最后才转回。
3. expert cross-attn 的 16 个 `k_proj/v_proj`（layers 1,3,…,15）是
   `SmolVLMWithExpertModel.__init__` 在 bf16 VLM 加载**之后**用默认 fp32 重建的
   `nn.Linear`；`from_pretrained` 把 checkpoint 的 bf16 值装进 fp32 参数，因此它们是
   “fp32 存储、bf16 数值”。旧的 `--dtype fp16` 只转 bf16 参数，漏掉了这 16 个。

## MVE-2 — fp16 attention/RoPE 引擎（S）

补丁：`scripts/fp16_attn_patch.py`（env `SMOLVLA_FP16_ATTN=1`，进程内 monkeypatch：

- `SmolVLMWithExpertModel.eager_attention_forward` → 去掉 q/k/score 的 fp32 cast，
  `finfo(fp16).min = -65504` 作为 mask 值，softmax 在 fp16；
- 模块级 `apply_rope` → sin/cos 仍在 fp32 算（只作用于 positions），转成张量 dtype
  后再旋转；
- `SmolVLMVisionAttention.forward` → 用 fp16 matmul/softmax 替换 SDPA math fallback
  （旧图里 34 个 ~1 ms 的 fp32 masked softmax + 36 个 fused SDPA 层，合计 57.3 ms
  串行和）；
- `cast_model_fp16()` → 除 `state_proj/action_in_proj/action_out_proj/
  action_time_mlp_in/out` 外全部参数转 fp16；16 个 k/v 投影的 bf16→fp16 是无损的。

第一次 patched eager 报 `RuntimeError: expected scalar type Half but found Float`
（`fp16_attn_patch.py:71`），即 q(fp16) × k(fp32)；定位到上述 k/v 参数后由
`cast_model_fp16()` 修复。

**数据流**：

```bash
SMOLVLA_FP16_ATTN=1 PYTHONPATH=~/smolvla-trt/pylibs \
  python export_full.py --dtype fp16 --dynamo 1 --optimize 0          # 133 s
python ort_fold.py onnx/smolvla_full_fp16_op20.onnx \
  onnx/smolvla_full_fp16_folded_attn.onnx                            # 10 s
python fix_sequence.py onnx/smolvla_full_fp16_folded_attn.onnx \
  onnx/smolvla_full_fp16_fix_attn.onnx                               # 271 Sequence → 542 Slice
trtexec --onnx=onnx/smolvla_full_fp16_fix_attn.onnx \
  --saveEngine=engines/smolvla_full_fp16_attn.engine \
  --timingCacheFile=engines/timing_cache.bin --memPoolSize=workspace:8192 \
  --skipInference                                                    # 160 s
```

新图：**17341 节点**；1508 个 MatMul **全部 fp16**；ONNX 层没有 Softmax 节点
（导出器把 fp16 softmax 分解为 ReduceMax/Sub/Exp/ReduceSum/Div，193 组）；Seq 算子 0。
engine 798 MB（836,175,012 B）。ORT 常量折叠后 vs 同图 eager：`max_abs` 0.02982 /
mean 2.20e-3（ORT CPU，仅作链路检查；TRT 实测见下）。

**基准**（`scripts/trt_bench.py`，50 iters，zero-copy）：

| fixture | p50 / min / max | vs 同图 eager（fp16） | vs 10 步 eager 参考 | finite |
|---|---|---|---:|---:|---|
| 第 100 帧 | **99.41 / 99.20 / 99.95 ms** | 0.00614 / 5.54e-4 | 0.01059 / 1.08e-3 | yes |
| 第 500 帧 | **99.41 / 99.21 / 99.76 ms** | 0.00276 / 3.31e-4 | 0.00303 / 3.26e-4 | yes |

旧引擎同场复测：105.62 / 105.43 ms，误差 0.00599 / 0.00511（vs 同图）/ 0.01026 /
0.00511（f1 生产 bf16；f2 旧 fp16）。**精度与旧引擎同级，延迟 −5.9%。**

**逐层 profile**（`trtexec --dumpProfile`，详细分类见
[data/profile_summary.md](data/profile_summary.md)）：

- 串行层和 207.4 → **198.7 ms/iter**（引擎 7 条辅助流并行，墙钟 99.4 ms）。
- attention/softmax 组：旧 fp32 masked softmax 33.57 + fused SDPA 23.71 + 分解
  softmax 3.59 = 60.9 ms → 新 fp16 softmax 31.1 ms；同时 matmul 47.4 → 66.3 ms
  （fused SDPA 变成显式 fp16 matmul），净 −10.9 ms 串行和，对应 −6.2 ms 墙钟。
- 剩余 fp32 RMSNorm 3.90 ms 串行和（约 1–2 ms 墙钟），收益不足以再承担数值风险。

## MVE-3 — 5 步去噪（S；只建不换）

导出 `--num-steps 5 --tag attn5`：新图 10411 节点、302 Slice、engine 781 MB，构建 74 s。
参考：同图 patched fp16 eager，`num_steps=5`。

| 项 | fixture1 | fixture2 |
|---|---:|---:|
| 5 步引擎 p50 / min / max | **82.93 / 82.82 / 83.23 ms**（12.06 Hz） | **82.80 / 82.70 / 83.29 ms**（12.08 Hz） |
| vs 5 步同图 eager | 0.00646 / 6.45e-4 | 0.00358 / 3.94e-4 |
| vs 10 步 eager 参考（f1 bf16 / f2 fp16） | **0.13222 / 9.20e-3** | **0.12175 / 8.84e-3** |
| 5 步 vs 10 步 eager（同权重） | **0.13651 / 9.37e-3**（相对 5.44%） | **0.11988 / 8.85e-3**（相对 10.71%） |

- 5 步相对 10 步的偏差是 fp16 精度误差的 10–20 倍，属于策略行为改变；owner 选择
  “只建不换”，10 步引擎仍是默认。
- 实测 82.9 ms 而非预估 ~75 ms：边际每步成本 **(99.41−82.93)/5 = 3.30 ms**，不是
  逐层 profile 里的 ~5 ms/step（那包含与 prefix 并行的固定开销）。

## MVE-4 — 拆引擎 / CUDA graph 对照（S；拒绝 H3）

同一新引擎：

| 运行方式 | 延迟 |
|---|---:|
| trtexec，CUDA graph **开**（默认） | mean 99.4231 / median 99.4265 ms |
| `trt_bench.py`，**不开** graph，`execute_async_v3` | p50 **99.4095 ms** |

差 ≈0.01 ms，**launch 开销已被整图执行吃掉**；逐步 CUDA graph 不会带来额外收益。
拆 prefix/step 的唯一潜在收益是 prefix KV cache 复用，但 SmolVLA 每个 chunk 都输入
新图像，没有复用场景；拆图还增加 16 层 KV cache（约 4.9 MB）的跨引擎拷贝。结论：
不做。


> 参考口径：fixture1 的 `fixtures/fixture.pt` 由生产 bf16 模型（`diag.py`）保存，
> 其 `eager_actions` 是 bf16；fixture2 的 `fixture2.py` 在保存前把 bf16 参数转成了
> fp16，因此 fixture2 的 `eager_actions` 是旧 fp16 参考，不是生产 bf16。fixture2 的
> “vs 10 步”数字应读作“vs 旧 fp16 10 步”，不能当作 bf16 精度证据。

## 验收对照

| 判据 | 结果 |
|---|---|
| H1 延迟 ≥3% | 5.9% ✅ |
| H1 vs bf16 `max_abs` ≤0.02 | 0.01059 / 0.00303 ✅ |
| H1 同图误差 ≤旧引擎 2× | 0.00614 vs 0.00599 ✅ |
| H1 finite | 两 fixture ✅ |
| H2 只建不换 | 已构建、未设默认 ✅ |
| H3 收益 <1% | 0.0% → 拒绝拆图 ✅ |

## 产物与日志

- 引擎（Orin）：`engines/smolvla_full_fp16.engine`（旧，105.5 ms）、
  `engines/smolvla_full_fp16_attn.engine`（新默认，99.4 ms）、
  `engines/smolvla_full_fp16_attn5.engine`（5 步，82.9 ms）。
- ONNX/ref（Orin）：`onnx/smolvla_full_fp16_fix_attn.onnx`、
  `onnx/smolvla_full_fp16_attn5_fix.onnx`、`onnx/ref*_fp16_*.pt`；
  旧图备份在 `onnx/oldattn/`。
- 数据：`data/trt_result_*.json`、`data/export_result_*.json`、
  `data/profile_summary.md`。
- 日志：`logs/build_fp16{attn,attn5}.log`、`logs/export_fp16{attn,attn5}.log`、
  `logs/trtexec_profile{,_attn}.txt`。
- 复现脚本：`scripts/`（`diag.py`、`fixture2.py` 需要 Orin 本地数据集；fixture
  张量与 engine 不入库）。
