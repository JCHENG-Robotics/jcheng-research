# Xiaomi-Robotics-U1 / U1-ScanAR（多视角生成与编辑，robotics.xiaomi.com）

- **类型**：一手来源（arXiv 全文 HTML、GitHub 仓库代码与测试、官方项目页、Hugging Face 模型元数据、U0/XR-1/RoboDojo 对照）。
- **访问日期**：2026-12-02。
- **阅读范围**：
  - 完整读取 arXiv:2612.01730v1 的 HTML 全文（574,534 B，含 Appendix A–D；正文约 103k 字符）。
  - 完整读取仓库 `README.md`、`guides/inference.md`、`guides/training.md`、`guides/web_service.md`、`guides/tasks_and_prompts.md`、`configs/train/*.yaml`、`pyproject.toml`、`src/xr_u1/prompts.py`、`processing.py`、`generation/hf.py`、`scanar/rules.py`、`serve/backend.py`、`serve/gateway/api.py`、`train/trainer.py`、`tests/*`、`ROADMAP.md`、`NOTICE`、仓库 tree/commits/issues/license。
  - 读取官方项目页全文；HF 模型元数据（镜像，权重未下载）；U0 README 全文与论文摘要；XR-1 沿用上一份报告的上下文；RoboDojo 榜单上下文。
  - **未做**：没有下载 50 MB 技术报告 PDF（用 arXiv HTML）；没有下载 68 GB 权重；没有运行 U1/ScanAR；没有复现 336-case 评测或真机实验；没有访问 ModelScope；没有读 U0/XR-1 论文全文；没有做独立第三方复现检索之外的实验。

## 关键 URL 与版本

| 项目 | 版本 / 标识 |
|---|---|
| 技术报告 | <https://arxiv.org/abs/2612.01730>，v1 2026-12-01 13:00:30 UTC，cs.RO |
| 代码仓库 | <https://github.com/XiaomiRobotics/Xiaomi-Robotics-U1> @ `47cac37fb9df1d219e2dfaa6d4445a429737bd32`（2026-12-02），Apache-2.0，3 commits |
| 项目页 | <https://robotics.xiaomi.com/xiaomi-robotics-u1.html> |
| 权重（AR） | HF `XiaomiRobotics/Xiaomi-Robotics-U1`，34,103,460,864 BF16 参数，`Qwen3ForCausalLM`，15 个 safetensors 分片，Apache-2.0；lastModified 2026-12-02 |
| 权重（ScanAR） | HF `XiaomiRobotics/Xiaomi-Robotics-U1-ScanAR`，14 个分片，Apache-2.0 |
| 视觉 tokenizer | `BAAI/Emu3.5-VisionTokenizer`，IBQ，16×16 px/token，131,072 codes，Apache-2.0 |
| 前代 | U0 仓库 @ `e722003980958f242203af265718ee980b834deb`；论文 arXiv:2607.11643（摘要称 38B；README 列 34B 与 4B 变体） |
| 下游策略 | XR-1 仓库 @ `0dd7aef8dc87296246aae812a1f59ccb708e5546`；arXiv:2607.15330；U1 实验用其 5B 权重 |
| 相关基准 | RoboDojo @ `87c83151bcd040c9d22dfeb81873321b60e4f477`；12-task Generalization suite |
| 依赖 | torch 2.8 / transformers 4.57 / vLLM 0.11.0（需 17 个 patch）；Python ≥3.10 |

## 事实摘要

1. **模型**：34B 纯自回归（Qwen3ForCausalLM 架构，64 层、hidden 5,120、GQA 64/8、QK-norm、282,926 token 词表），从 Emu3.5 初始化。输入是多视角 RGB + 文本；输出是编辑/生成的多视角 RGB。视觉 token 由 Emu3.5 IBQ tokenizer 编码，16×16 px/token。
2. **任务**：
   - `scene_gen`：给定机器人臂型 + 四段场景描述（Workspace / Objects / Lighting / Background）+ 六键双臂本体感受（左右 EE 位置、四元数、夹爪开度），生成 3 视角（head、left wrist、right wrist）。支持 `AgiBot G1`、`AgiBot G2`、`ARX Robot`、`AgileX Aloha`；**没有 PiPER/ArmPi**。
   - `scene_edit`：给定编辑指令 + 1–8 视角，输出编辑后的视角；支持 transfer、replace、add、remove、move 五类，单次最多 4 条编辑组合。
3. **训练**：SFT 10,000 步、global batch 1,024、8K packed 序列；GRPO 130 步、128 prompts × 8 rollouts，Gemini 4 Argon 五项奖励；ScanAR 从 RL checkpoint 再训 3,000 步（无新参数）。训练数据 170 个 source，包含 AgiBotWorld-Beta、Galexea Open-World、GenieSim 3.0、InternData-A1、RoboCOIN、GOKU、ScanNet++、DL3DV-10K、Open X-Embodiment、私有双臂数据、通用 T2I/X2I；论文 Table 2 列出各 source 数量（如 GenieSim 模拟编辑 19.6M、通用 T2I 5.40M、X2I 2.42M）。
4. **ScanAR**：首行因果、一次 commit pass、后续每行并行；解码深度 H×W → H+W。H20 单卡 512×512：1,024 步 / 57.17 s → 64 步 / 4.37 s，端到端 13.1×；质量 6.56 → 6.28（−0.28）。
5. **编辑基准**：336 个三视角 case，来自 7 个机器人数据集，六类（84 transfer / 42 replace FG / 84 replace BG / 42 add / 42 remove / 42 move），Gemini 4 Argon 单评委，1–10 分。U1：IF 6.75 / OP 6.38 / MVC 6.54 / Avg 6.56；Nano Banana 2.1：6.68 / 6.74 / 6.15 / 6.52；GPT-Image-2.5-Sunburst：6.35。论文明确说单评委、小差距要谨慎；U1 在 Transfer 上排第 4（6.61 vs Nano 6.81）。
6. **RoboDojo 仿真**：12 个 Generalization 任务，ARX-X5，Isaac Sim，每个任务 100 条官方 demo，3 seeds × 25 episodes = 75 rollouts/task/split；Base vs Aug（U1 编辑，p_aug=0.5）。Random SR 4.4%（40/900）→ 16.3%（147/900）；Clean 24.6%（221/900）→ 24.4%（220/900）；Random progress 9.2% → 21.9%。逐任务差异大：Stack Bowls Clean 84.0→78.7、Sweep Blocks Clean 12.0→4.0、Hang Mugs Random 0→0、Sweep Blocks Random 0→0。
7. **真机**：5 个双臂任务（Store Condiments、Pack Fruit、Pack Phone、Charge Earbuds、Shelve Book），1–8 小时 demo/任务，Base vs Aug 10K steps / batch 384 / p_aug=0.5；3 rollouts per layout（1 ID + 3 OOD）= 120 trials。OOD SR 5/45（11.1%）→ 37/45（82.2%）；OOD progress 48.3% → 93.6%；ID SR 10/15（66.7%）→ 13/15（86.7%）。Wilson 95% CI 约 [4.8, 23.5] → [68.7, 90.7]。
8. **硬件**：34B bf16 约 68 GB；README 建议 1×96 GB 或 2×80 GB（vLLM `--tp 2` / `device_map="auto"`）；`scene_edit` 三视角 592×448：AR-transformers 384 s、AR-vLLM 81 s、ScanAR-transformers 31 s、ScanAR-vLLM 14 s（1×H20），`--tp 2` 约 10.5 s。训练指南：34B AR 8×H20 141 GB、102 s/step、81 GiB peak；GRPO 用 16 nodes × 8 GPUs。
9. **代码事实**：
   - `src/xr_u1/prompts.py:95–96`：`SCENE_GEN_VIEWS` 与 `ARM_TYPES`；无 PiPER。
   - `prompts.py:211`：`MAX_EDITS = 4`；`prompts.py:233`：`scene_edit takes 1 to 8 views`；`prompts.py:240–243`：编辑 prompt 只是 `VIS * len(images)`，无视角标签；`prompts.py:236–239`：所有视角 resize 到第一张的尺寸。
   - `prompts.py:225–228`：`multi_view_consistency()` 仅对 lighting 返回 `High`，其余 `Low`；`scene_edit` 把这个 tag 写进推理 prompt。论文 Method 说 “inference always requests High”；代码与论文不一致，测试辅助函数 `pack_mvc`（`tests/test_prompts.py`）断言的是训练 packing 规则（非 lighting → Low）。
   - `processing.py:24–38`：输入约 512×512，边长 16 的倍数；`processing.py:90–128`：图像 block `<|image start|>H*W<|image token|> ...`，视觉 token id `151854 + code`。
   - `generation/hf.py:151–163`：`AutoModelForCausalLM.from_pretrained`，`device_map="cuda"`；`hf.py:217–222`：CFG 条件/无条件作为 batch 2。
   - `scanar/rules.py:5–18, 143–157`：行并行 attention/commit 规则，训练与推理共用。
   - `serve/backend.py:187–209`：`/v1/completions`；`serve/gateway/api.py:79–80`：CORS `*`、无 auth；`api.py:253`：默认 host `127.0.0.1`。
   - `train/trainer.py`：FSDP2、bf16、fp32 master、activation checkpointing、DCP checkpoint、HF export；8×80 GB+。
   - `tests/`：prompt 与真实训练行逐字符对齐、ScanAR layout/decoding 一致性、train config 解析、gateway fake backend/VLM；**无 CI**、无质量测试、无 336-case 基准 harness。
10. **发布与许可**：代码/权重 Apache-2.0；`NOTICE` 列 Emu3.5（Apache-2.0）、vLLM（Apache-2.0）、three.js（MIT）。`ROADMAP.md` 里 “Hugging Face / ModelScope model cards” 仍未勾选，尽管模型卡/权重已存在（roadmap 滞后）。
11. **覆盖与独立证据**：发布 1 天；GitHub 9 stars / 0 forks / 0 issues / 3 commits；HF 8 downloads / 3 likes（AR）。中文媒体（IT之家、财联社、凤凰、DoNews、36Kr、潮新闻）只有发布级报道；未找到独立复现、人工评测或第三方 benchmark。项目页有 Beta Access（问卷星 `https://www.wjx.top/vm/h0eMeQY.aspx`），但无公开 API。

## 关键限制

- 没有运行模型；6.56 / 82.2 均为作者报告，不是本机复现。
- 336-case benchmark 未找到公开版本；评测是单一 VLM 评委（Gemini 4 Argon），论文未说明 held-out split / 泄漏检查；U1 的 6.56 vs 6.52 只差 0.04。
- 真机 45 次 OOD trials/policy、3 trials/layout、5 任务；效应大但样本小，未描述盲评。
- 仿真 Clean 平均基本持平，逐任务有回退；Random 增益集中在少数任务。
- 代码只支持 3 视角训练/评测；`scene_edit` 虽接受 1–8 视角，但无 2 视角/单臂证据，无视角标签，且统一 resize 到第一张。
- 论文说推理总是 `High` 一致性 tag，发布代码对非 lighting 编辑写 `Low`；影响未测。
- 全量训练数据（含私有双臂数据、19.6M 模拟编辑）与 336-case benchmark 未发布；代码/权重可微调，但论文数字不可完整复现。
- vLLM 0.11.0 + 17 个 patch、torch/transformers 版本钉死，维护风险；无 CI。
- U0 论文摘要称 38B，仓库写 34B 并有 4B 变体；“U1 是 U0 继任者”来自 U1 README，未独立核实。

## 关联报告

- [Xiaomi-Robotics-U1: a multi-view editing data engine — evidence and fit for the PiPER cell](../../reports/20261202-xiaomi-robotics-u1.md)
