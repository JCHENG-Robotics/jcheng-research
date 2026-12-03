# CogACT2 — simple VLA pretraining, camera-space actions, ImageAct

- **类型**：一手论文（arXiv:2611.37948v1，全文 HTML + 附录 A–C）+ 官方代码仓库 +
  官方 Hugging Face 权重/配置 + 项目页
- **访问日期**：2026-12-03
- **阅读范围**：
  - 论文：arXiv HTML v1 全文（抽取 927 行 / 110,883 B），§1–§7、Table 1–12、
    Figure 1–8、Appendix A–C；**未下载 PDF**。
  - 代码：`microsoft/CogACT2` @
    `4e9eb22462f8b439e37fad4c4eafd1bcbb182527`（2026-11-30），README、
    `doc/inference.md`、`pyproject.toml`、`cogact/` 推理/模型/数据工具、
    `benchmarks/` 适配器与测试清单、`LICENCE.txt`、`TRANSPARENCY.md`、
    `THIRD_PARTY_NOTICES.md`。
  - 权重：HF API 元数据（4 个 checkpoint 的文件大小、`config.yaml`、
    `action_feature.json`）；**未下载 12.2 GB 权重**，未检查 state_dict key。
  - 基座：HF `Alibaba-DAMO-Academy/RynnBrain1.1-2B` 元数据
    （Apache-2.0，`model.safetensors` 4,426,558,864 B）。
- **本地副本**：无（未存 PDF/权重；5 MB 门禁与 12.2 GB 体积均不适合入库）。
- **许可**：论文 arXiv 页 **CC BY 4.0**；代码 **MIT**；基座 VLM
  **Apache-2.0**；HF checkpoint 仓库**未声明 license、无 model card README**
  （API `tags` 只有 `region:us`）。权重可否商用需单独法律判断，不能由代码
  MIT 推出。

## 来源

- Liang, Y., Luo, L., Yao, C., Liu, Z., Chen, X., Xu, S., et al.
  *CogACT2: Pretraining Simple Vision-Language-Action Models for Strong and
  Generalizable Robotic Manipulation*. arXiv:2611.37948v1, 2026-11-27.
  <https://arxiv.org/abs/2611.37948>
- 项目页：<https://microsoft.github.io/CogACT2/>
- 代码：<https://github.com/microsoft/CogACT2> @ `4e9eb22`（MIT）
- 权重集合：<https://huggingface.co/collections/microsoft/cogact2>
  - `microsoft/CogACT2-LIBERO`
  - `microsoft/CogACT2-RoboTwin-Clean`
  - `microsoft/CogACT2-RoboTwin-CleanRandom`
  - `microsoft/CogACT2-RoboDojo`
- 基座 VLM：<https://huggingface.co/Alibaba-DAMO-Academy/RynnBrain1.1-2B>
- 前作：Li, Q., Liang, Y., Wang, Z., et al. *CogACT: A Foundational
  Vision-Language-Action Model for Synergizing Cognition and Action in Robotic
  Manipulation*. arXiv:2411.19650 (2024). <https://arxiv.org/abs/2411.19650>

## 论文声称的核心结果（作者报告值，未独立复现）

- 模型 **2.4B** 参数；LIBERO **99.4%**、LIBERO-Plus **94.6%**、
  LIBERO-Pro **63.2%**（5 次评测的均值±std：0.15/0.24/0.25）。
- RoboTwin 2.0 clean-only：Clean **90.4** / Random **74.0** / Avg **82.2**；
  clean+random：**95.9 / 94.8 / 95.3**。
- RoboDojo：SR **26.53** / score **32.24**（表内低于 VPP2 的 32.26/39.26，
  高于 InternW0-Δ 的 23.91/30.77）。
- RoboTwin-Instr（本文新提出）：**61.2%**（23 tasks / 460 episodes / 6 suites）。
- 真机：AGIBOT G1 Pick–Place Seen 93.3 / Unseen 60.0；Pick–Pass–Place
  Seen 90.0 / Unseen 46.7；Pour Water 80.0；Pour Tea 93.3。AGIBOT G2
  Laundry 100.0 / Workpiece 86.7；WUJI-1 灵巧手 Bottle-cap 53.3 /
  Playing-card 60.0。无预训练基线在灵巧手两项均为 0.0。
- 推理：单个 RTX 5090 上 **93 ms/chunk**（10 flow steps，FlashAttention +
  CUDA graph）。

## 方法要点

- **架构**：RynnBrain1.1-2B（Qwen3.5-2B 系）VLM + DiT-L action transformer；
  所有最终层 vision-language token 与 action/state token 做 full self-attention；
  state、相机 FOV（内参的视场角）和 flow time 通过 shared AdaLN 注入；
  flow matching，`x0` prediction，默认 chunk `T=30`。
- **输入**：4 张图（主相机当前帧、左右腕当前帧、主相机 1 s 前历史帧）；
  腕部缺失可省略；可加 anchor/history。
- **动作/状态接口**：camera-space EEF pose（平移 + 6D rotation + 夹爪开合），
  参考相机通常是 head camera；双臂夹爪 20 维，双臂 MANO 灵巧手 108 维；
  state 128 维 + 10 个 MANO shape 参数/手；每维带 availability mask；
  **不含关节角**。
- **数据**：8 个公开机器人数据源，处理后 **2,496,452 episodes / 9,844 h**；
  ImageAct 过滤后 **23.89M images / 77.98M objects**；约 2.5K h egocentric
  human video。预训练采样比 robot:ImageAct:human = **15:3:1**。
- **相机标定**：PnP 初始化（DINOv2 特征 + CoTracker3 跟踪 EEF origin，
  或多点 + URDF 候选）+ SAM3 silhouette IoU 选候选 + 可微 URDF 渲染联合
  优化 camera extrinsics / 双臂 base 相对位姿 / 时间偏移 + calibration pool
  扩展到未解算 episode。
- **ImageAct**：7 类任务（Touch box center、Touch surface point、Move to
  target pose w.r.t. object、Move to target pose、Pick up、Push、Rotate），
  7 个具身，M 个初始臂姿；把静态图 + 已知几何转成 instruction-conditioned
  camera-space 轨迹；在线生成；指令模板含
  “The action was synthetically generated.”；标称平移速度 0.4 m/s，只保留
  第一个 action chunk。
- **训练**：AdamW，VLM lr 1e-5 / action transformer lr 1e-4，前 5,000 步
  VLM lr=0、action warmup；batch 2,048；16 个独立 noise/flow-time 样本；
  EMA @150K steps；**32×B200 × ~6 天**。fine-tune 8×B200 × 1–2 天。
- **关键消融**：预训练本身 +35.0（RoboTwin random）/ +19.1（RoboTwin-Instr）/
  +3.5（Clean）；ImageAct +1.1 / +3.5 / +1.1（RoboDojo 13.1→14.2）；
  加 box 监督再 +1.4（random）；mixed robot/camera space 比统一 camera space
  低 1.0 / 1.5 / 2.0；Language CFG 把 RoboTwin random 70.7→74.0；
  RynnBrain 比 Qwen3.5-2B 在 random 上高 2.9。
- **结论**：模型复杂度不是唯一路径；scalable supervision + 有效预训练可以让
  简单架构达到强泛化。

## 代码与发布事实

- 仓库 **MIT**；created 2026-09-22；pushed 2026-11-30；17 stars / 0 forks /
  1 open issue（license bot）；无 release/tag；本次为 shallow clone，
  HEAD `4e9eb22`。
- 仓库实际包含：推理服务 `cogact-infer`（Flask，`127.0.0.1:5600`，
  `GET /config`、`POST /infer`）、模型/策略头、数据工具、6 个 benchmark
  适配器、160 个 benchmark 测试；**没有 `assets/`**（URDF、anchor 缺失）。
- **只发布推理与评测**：README 的 Planned Releases 明确写
  “Pretrained model and fine-tuning code [2026-12]” 未完成；
  “ImageAct code and data”、“Robot camera calibration data and scripts”
  均未完成。
- **训练入口不完整**：`cogact/training/train.py:37` 导入
  `cogact.datasets.materialize`、`:43` 导入
  `cogact.models.loss.keypoint_loss`，两个模块都不在仓库；
  `cogact/datasets/` 只有 `utils/`；没有训练 config。
- **checkpoint 文件约 12.2 GB，服务默认按 fp32 加载**：4 个 `weights_ema.pt` 约 **12.2 GB**
  （LIBERO 12,229,642,565 B；RoboTwin-CleanRandom 12,204,575,821 B；
  RoboTwin-Clean 12,204,589,389 B；RoboDojo 12,204,562,361 B）。
  按 fp32 约 3.06B 个值、按 bf16 约 6.1B 个值，与论文 2.4B 不一致；未检查
  dtype 与 key，差异原因未知。
- **默认推理精度是 fp32 权重**：`cogact/inference/service.py:83-84`
  `use_bf16=False`；`cogact/inference/serve.py:334-368` 没有把权重转 bf16
  的 CLI；`--inference-preset bf16_trim` 只开 autocast
  （`service.py:119-125`），且禁止 `use_bf16`。代码中没有量化/4-bit 路径。
- **release config 差异**：LIBERO checkpoint 是 `action_space: robot` /
  `state_space: robot` / `translation_action_from_state_type: global_init` /
  chunk 16 / 2 views + `history -30`；RoboTwin 与 RoboDojo 是
  `action_space: camera` / `state_space: camera` / `abs` / chunk 30 /
  3 views。即“camera space”是预训练与多数 checkpoint 的选择，不是所有
  checkpoint 的强制。
- **ImageAct 代码是骨架**：`cogact/utils/arm_renderer/registry.py:211-221`
  把 `piper` 注册为 7 个具身之一（`joint1..joint6` + `joint7/8` 夹爪、
  `link6` EEF、`ee_convention_R=diag(-1,-1,1)`、
  `urdf_rel="piper/piper.urdf"`）；`sample_camera.py:93` 给 Piper 相机距离
  尺度 1.09；`sample_anchor.py:31` 把 `piper` 列入 anchor 目录。但
  `ARM_ASSETS_ROOT`/`assets/arm_urdfs` 与 `assets/init_pose_anchors` 不在
  仓库，渲染器不能直接跑。这是“管线支持 Piper”的代码证据，**不是**
  “发布 checkpoint 用 Piper 渲染数据训练过”的证明。
- **打包不一致**：`pyproject.toml:13` 写 `torch==2.14.1`，
  `benchmarks/inference/model-requirements.txt:4` 写 `torch==2.6.0+cu124`；
  两个安装路径的 torch 约束冲突。
- **Transparency note**：明确写模型不提供 collision avoidance、workspace
  enforcement、emergency stopping、force limits，定位为 research artifact /
  controlled laboratory；这与论文没有 Limitations 节形成对比。

## 关键限制（与 JCHENG 决策相关）

- 没有独立复现；论文 v1 上线 6 天（2026-11-27），GitHub 17 stars、HF
  LIBERO checkpoint 53 downloads。
- 真机 trial 数、置信区间、重复 seed 未报告；G1/G2/WUJI 的百分比与
  n=15/条件一致，但这是推断。
- “无预训练”基线仍在同一大规模 fine-tune 数据上训练（G1 30,625 eps /
  64.1 h），不是小数据基线。
- ImageAct 的真机增益与 robot data + human data 混在一起，没有单独的
  ImageAct 真机消融；仿真消融的 ImageAct 增益只有 +1.1～+3.5 点。
- RoboTwin-Instr 是本文自建 benchmark，没有第三方复现或 leaderboard。
- 相机空间统一依赖重型标定管线，且该管线代码/数据未发布；失败模式
  （EEF 不可见、视频-状态不同步、双臂 base 不一致、多相机）正是实机
  数据最容易出问题的地方。
- 模型输出是 absolute EEF target，不含碰撞/工作空间/力/可达性检查；
  下游控制器必须自己做。
