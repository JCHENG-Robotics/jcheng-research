# 实验设计 — SmolVLA 的 TensorRT fp16 attention/RoPE 与 5 步去噪

- **日期**：2026-11-29
- **状态**：已运行（2026-11-29，S）；本记录为工程优化迭代的事后整理，设计在每次构建前固定
- **负责人**：J. Cheng（决策/授权），ZCode（执行/分析）
- **相关报告**：`../../reports/20261129-smolvla-trt-fp16-attention.md`
- **前置实验**：同一 Orin 上的整图 ONNX/TensorRT 导出（10 步、fp16 混合精度，旧引擎
  p50 105.5 ms）；本实验接续其“可选的下一步”②/①/③
- **目标主机**：Jetson AGX Orin 64GB，`ckw@192.168.10.101`，L4T R39.2.2，
  TensorRT 11.4.1.31，Python 3.12，torch 2.15.0+cu132，transformers 5.22.2，
  lerobot 0.7.1
- **模型**：`lerobot/smolvla_base`，`num_steps=10`、`chunk_size=50`、3 路 512×512
  相机、16 层 VLM + 16 层 expert、`attention_mode=cross_attn`

> 本文件只描述设计与门禁，不包含可被机器人加载的代码。模型权重、ONNX、engine 和
> fixture 留在 Orin 的 `~/smolvla-trt/`，不进入 git。

---

## 0. 背景与前置事实

前置实验把一个 10 步去噪的整图导出为 ONNX（dynamo、`optimize=False`、opset 20），
经 ORT 常量折叠、`SplitToSequence/SequenceAt → Slice` 改写后由 trtexec 11.4 构建为
fp16 混合精度引擎，p50 **105.5 ms**（eager bf16 575 ms，torch.compile 163.5 ms）。
前置实验留下的三个候选：

1. 减少 `num_steps`（10→5），会改变策略行为；
2. 把 attention/RoPE 的 fp32 upcast 改成 fp16，让 TRT 走 fp16 tensor-core attention；
3. 拆 prefix/step 两引擎做逐步 CUDA graph。

本实验分别验证 2、1、3，并给出是否采纳的量化依据。**不涉及**实机运动：base 策略是
6-DoF，动作不能下发 PiPER，本实验只做运行时/延迟与数值验证。

---

## 1. 假设

- **H1（attention/RoPE 精度）**：lerobot 自定义 attention 的 fp32 upcast 是
  fp16 图中剩余的主要 fp32 岛屿；改成 fp16 后引擎延迟下降 ≥3%，对生产 bf16 eager
  的 `max_abs` 不高于旧引擎的 0.0103（即 ≤0.02），两个 fixture 均有限值。
- **H2（5 步去噪）**：`num_steps=5` 把去噪段耗时减半，但相对 10 步的动作偏差
  显著大于 fp16 精度误差（预期 `max_abs` 0.05–0.2），因此只能作为 owner 明确接受的
  可选档，不能默认替换。
- **H3（拆引擎/CUDA graph）**：整图引擎的 kernel launch 开销已被 CUDA graph/流重叠
  吃掉；拆 prefix/step + 逐步 CUDA graph 的墙钟收益 <1%，不值得工程投入。

---

## 2. 基线

| 基线 | 值 | 来源 |
|---|---|---|
| 旧 fp16 整图引擎（10 步） | p50 **105.53 ms**（min 105.34 / max 105.75，9.48 Hz） | `data/trt_result_fp16.json` |
| 旧引擎 vs 同图 eager | `max_abs` 0.00599 / mean 5.46e-4 | 同上 |
| 旧引擎 vs 生产 bf16 eager | `max_abs` 0.01026 / mean 1.17e-3 | 同上 |
| eager fp16（同图） | 1063.9 ms / chunk | `logs/export_fp16_noopt.log` |
| eager bf16（生产） | 575 ms / chunk | 前置实验 |
| torch.compile | 163.5 ms | 前置实验 |

## 3. 变量与控制

| 变量 | 水平 | 控制方式 |
|---|---|---|
| attention/RoPE 精度 | 旧：QK^T+softmax+RoPE 旋转 fp32；新：全 fp16 | `fp16_attn_patch.py` + env `SMOLVLA_FP16_ATTN=1`，导出进程内 monkeypatch，不改 `/opt/jcheng/lerobot` |
| expert cross-attn k/v 投影 dtype | 旧：16 个 fp32 参数（bf16 值）；新：fp16 | `cast_model_fp16()`，保留 5 个 fp32 action/state 头 |
| 去噪步数 | 10 / 5 | `export_full.py --num-steps` |
| 引擎拆分 | 整图（不拆） | 只做整图；H3 用 CUDA graph 开关对照，不实际拆图 |

**控制量（保持不变）**：两个真实帧 fixture（数据集第 100/500 帧）、同一 pre/post
processor、同一噪声张量、同一导出/折叠/改写/构建参数、同一 `trt_bench.py`（50 次、
zero-copy `execute_async_v3`）、同一 Orin 主机与电源模式、同一 timing cache 目录。

## 4. 环境

| 项 | 值 |
|---|---|
| 主机 | Jetson AGX Orin 64GB，`ubuntu`，aarch64，12 核，61 GB RAM |
| 系统 | L4T **R39.2.2**（`/etc/nv_tegra_release`），kernel 6.8.12-1029-tegra |
| TensorRT | **11.4.1.31**（强类型解析；`trtexec` 无 `--fp16/--bf16` 标志） |
| Python / torch | 3.12（conda `lerobot-smolvla`）/ 2.15.0+cu132 |
| lerobot / transformers | 0.7.1 / 5.22.2 |
| 模型 | `lerobot/smolvla_base`；参数混合 bf16 + fp32 action/state 头 |
| ONNX 工具链 | 隔离在 `~/smolvla-trt/pylibs`（onnx/onnxscript/onnx-ir/onnxruntime） |
| 数据 | Orin 本地 LeRobot 数据集 `~/Areas/robotics-lab/piper_datasets/training/piper_20261129_085556_train_20261129_094353`，第 100/500 帧 |

## 5. 指标

1. **延迟**：`trt_bench.py` p50/min/max（50 iters，10 warmup），以及 trtexec 的
   CUDA-graph 开/关对照。
2. **数值**：引擎输出 vs 同图 eager（patched fp16）与 vs 生产 bf16 eager 的
   `max_abs/mean_abs`；`isfinite`。
3. **行为**：5 步 vs 10 步的动作偏差（同权重 eager，两 fixture）。
4. **图结构**：ONNX 的 op/dtype 普查（fp32 MatMul、fp32 Softmax、Cast 对数）。
5. **成本**：engine 大小、构建时间、导出时间。

## 6. 验收与失败判据

**H1 接受**：新引擎 p50 比旧引擎低 ≥3%；vs 生产 bf16 eager `max_abs` ≤0.02；
两 fixture `isfinite`；同图 eager 误差 ≤旧引擎的 2 倍。
**H1 拒绝**：`max_abs > 0.05`、出现 NaN/Inf、或延迟无改善。

**H2 只建不换**：构建 5 步引擎并测延迟/偏差；只有 owner 明确接受“动作分布改变”才
考虑设为默认。**H3 拒绝**：CUDA-graph 开/关差 <1%，或拆图收益 <2 ms。

## 7. 记录方式

- 脚本：`experiments/20261129-smolvla-trt/scripts/`（导出、补丁、折叠、改写、基准、
  fixture、dtype 普查）。
- 数据：`data/trt_result_*.json`、`data/export_result_*.json`、`data/profile_summary.md`。
- 日志：`logs/build_*.log`、`logs/export_*.log`、`logs/trtexec_profile*.txt`。
- 产物（不入库）：Orin `~/smolvla-trt/engines/{smolvla_full_fp16,smolvla_full_fp16_attn,
  smolvla_full_fp16_attn5}.engine`；ONNX 与 ref 张量同目录。

## 8. 回滚

- 补丁由 env 控制且只作用于导出/测量进程；`/opt/jcheng/lerobot` 未被修改。
- 旧引擎 `smolvla_full_fp16.engine` 与旧 ref 保留；10 步 fp16-attention 引擎作为新
  默认候选，5 步引擎单独命名，不覆盖任何默认路径。
- 若新引擎数值不可接受，删除 `*_attn*.engine` 即可回到 105.5 ms 基线。

## 9. 不在范围内

- 实机部署、策略成功率、6-DoF→PiPER 动作映射；
- 训练/微调、数据集质量；
- bf16 引擎、视觉输入分辨率/相机数裁剪、prefix KV cache 复用（后续候选）。
