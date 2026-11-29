# SmolVLA + TensorRT 11 toolchain (source record)

- **类型**：模型卡 + 已安装库/工具链版本记录（工程记录，不是论文综述）。
- **访问日期**：2026-11-29
- **阅读范围**：`lerobot/smolvla_base` 模型卡；Orin 上 lerobot 0.7.1、
  transformers 5.22.2、PyTorch 2.15.0+cu132、TensorRT 11.4.1.31 的已安装代码与
  `--help`；`~/smolvla-trt/` 的导出/构建/基准脚本。**未**运行 SmolVLA 论文的
  任何评测，也不引用其成功率作为本记录的证据。
- **许可**：lerobot 代码 Apache-2.0；SmolVLA 权重按其模型卡许可使用；本文只记录
  版本与接口，不再分发权重。

## 来源

- 模型：`lerobot/smolvla_base` — <https://huggingface.co/lerobot/smolvla_base>
  （访问 2026-11-29）。本地加载环境：conda `lerobot-smolvla`，Python 3.12。
- 实现：lerobot **0.7.1**，`/opt/jcheng/lerobot/src/lerobot/policies/smolvla/`
  （`modeling_smolvla.py`、`smolvlm_with_expert.py`、`processor_smolvla.py`）。
  该安装不是 git checkout，版本由 conda 环境固定。
- 视觉/语言骨干：`HuggingFaceTB/SmolVLM2-500M-Video-Instruct`，由 lerobot 在
  构造 `SmolVLMWithExpertModel` 时以 bf16 加载；transformers **5.22.2**。
- 运行时：PyTorch **2.15.0+cu132**；TensorRT **11.4.1.31**（`/usr/bin/trtexec`，
  强类型，无 `--fp16/--bf16`）；ONNX opset 20；onnx/onnxscript/onnx-ir/
  onnxruntime 安装在 `~/smolvla-trt/pylibs`（隔离，不动 conda）。
- 主机：Jetson AGX Orin 64GB，L4T **R39.2.2**（`/etc/nv_tegra_release`），
  kernel `6.8.12-1029-tegra`，12 核，61 GB RAM，`ckw@192.168.10.101`。

## 关键接口事实（A：读取配置/代码）

- `num_steps=10`、`chunk_size=50`、`max_state_dim=max_action_dim=32`、
  `tokenizer_max_length=48`、`attention_mode=cross_attn`、16 层 VLM + 16 层
  expert、`self_attn_every_n_layers=2`、3 路图像 512×512、`prefix_length=0`
  （config）但实际 prefix 序列 **241** token（3×64 视觉 + 48 语言 + 1 state）。
- KV cache：16 层 `[1,5,241,64]` bf16。
- 导出图 I/O：`image0/1/2` half (1,3,512,512)、`lang_tokens` int64、
  `lang_masks` bool、`state` float32、`noise` float32 → `actions` float32
  (1,50,32)。整图包含 10 步 Euler 去噪。
- 生产模型参数混合精度：VLM/vision/expert bf16；`state_proj`、
  `action_in_proj`、`action_out_proj`、`action_time_mlp_in/out` fp32；此外
  `lm_expert.layers.{1,3,…,15}.self_attn.k_proj/v_proj` 是在 bf16 加载后重建的
  fp32 参数（值为 bf16），见报告 §06。
- 产物（Orin，不入库）：`~/smolvla-trt/engines/smolvla_full_fp16_attn.engine`
  （10 步，99.41 ms）、`..._attn5.engine`（5 步，82.93 ms）、
  `smolvla_full_fp16.engine`（旧，105.53 ms）；ONNX/ref 在 `~/smolvla-trt/onnx/`。

## 关联

- 实验：[`experiments/20261129-smolvla-trt/`](../../experiments/20261129-smolvla-trt/design.md)
- 报告：[`reports/20261129-smolvla-trt-fp16-attention.md`](../../reports/20261129-smolvla-trt-fp16-attention.md)
- 邻近记录：[ROS2SmolVLA](ros2smolvla.md)（SmolVLA 的 ROS 2 集成，不同工作）。
