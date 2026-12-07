# HexaShell 调研｜JCHENG-Robotics 的跨设备技能复用、Agent 编排与物理验收

> Report status: **draft**. Date: 2026-12-07（Australia/Perth）。
> Author: Codex. Reviewer: pending.
> Decision this informs: JCHENG-Robotics 应吸收 HexaShell 的哪些设计，如何验证跨设备复用，以及托盘工位应优先验证哪些观测。
> Research boundary: 公开论文与榜单、固定版本源码、选定的上游离线测试，以及 JCHENG 公开仓库和历史证据的只读审查。未启动模型服务或真实机器人，未运行本报告提出的两项实验。

## 01. Executive Summary

| 结论 | 等级 | 依据 |
|---|---|---|
| HexaShell 是有实机案例的任务级机器人 Agent 框架。VLM 生成 Python，通过受限 API 看图、测量、调用动作并检查反馈。底层服务负责规划与执行。 | A | 双臂 URAI 与单臂 FR3 的代码链路见 §06。 |
| RoboDojo 官方榜登记 HexaShell* 为 **89.80 进度分 / 87.52% 成功率**，四维均值不含 Open。委员会写明有多轮回放调参与提示词阈值等规则差异。RoboCasa365 当前榜单列 **79.5**，复合未见任务使用无技能结果。 | A | 榜单、委员会规则差异说明、版本化 README，见 §05。 |
| 作者报告双臂 PiPER-X **76/90**、FR3 **41/50**。前者按另一模型判定，公开适配器涉及的五个任务是 **44/50**。FR3 的紧配合插拔运营记录中 **54 条已判定记录全部失败**。 | A（作者记录及其适用范围） | 仓库 PDF 表 2、附录 K/K.1 和 README 实机小节。 |
| 生态优先验证同一任务、技能版本和物理验收能否跨设备与场景复用。先比较确定性 recipe，再在离线条件下量化受限 Agent 的增量。 | C | 异构适配已有外部演示，JCHENG 已有声明和隔离适配器；本生态的迁移成本和表现待测。 |
| 当前托盘工位先做**独立入槽验收与缺证据拒判**。借鉴观测可追溯、几何质量以及有来源的失败经验，接在现有技能结果与回放机制上。整套 Agent 作为后续仿真研究候选。 | C | 已有失败首先暴露了托盘与夹具状态的可观测性问题。公开 URAI 依赖也有明确缺口。 |

## 02. Research Questions

1. 共享工具、Agent 推理、相机几何和任务技能分别贡献了什么？哪些比较控制了变量？
2. 榜单、论文、公开源代码和实机验收各能支持什么？以公开依赖能否复现实机链路？
3. JCHENG 能否复用同一任务图、技能版本和物理后置条件，在 ArmPi Ultra 与 PiPER X、两套桌面场景上只替换设备绑定和场景参数？迁移改动量分布在哪里？
4. 在固定技能、输入和预算的条件下，Agent 面对指令歧义、观测失效和执行失败，能否提高正确完成或正确转人工的比例？托盘实际入槽能否先通过独立几何证据验证？

沿用已冻结基线、场景标定、能力声明与网关权限。托盘实验只读回放，跨设备实验先使用离线 mock 或已就绪的共同仿真后端。真机结论只适用于对应设备与试次。

## 03. Current System Analysis

| 当前层或资产 | 已查证内容 | 对判断的影响 |
|---|---|---|
| 实验室检测与规划 | 公开感知文档记录了顶视已知矩形、工位坐标和透明托盘造成的深度失效。 | A（公开文档）／C（迁移判断）：先量化独立视角的可见性、标定与时序。 [感知快照](https://github.com/JCHENG-Robotics/jcheng-perception/blob/7a496cf84fc38b06231abc9cf4a55cf38980ffb0/README.md) |
| 实验室执行与验收 | 公开记录有一次受监督完整抓放成功及一次托盘复试失败。复试的放置动作均返回 `COMPLETED`，现场人员确认托盘未入槽。 | A（所读记录）：执行完成、抓牢、已入槽是不同可观测事件。现有案例不提供复现成功率。 [单次成功](https://github.com/JCHENG-Robotics/jcheng-system/blob/3bcc22eea93ad8e4ffe9d7963630b2194239383f/deploy/piper-cell/evidence/20261201_pick_place/README.md) · [复试失败](https://github.com/JCHENG-Robotics/jcheng-system/blob/3bcc22eea93ad8e4ffe9d7963630b2194239383f/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/README.md) |
| `jcheng-skills` | `skill-result.v1` 区分 `execution`、`physical` 与回放来源。回放清单已有入槽、槽缘、空框和抓取失败类样本。 | A：观察和物理判定可复用既有 schema；现有公开样本适合做开发夹具。 [技能结果](https://github.com/JCHENG-Robotics/jcheng-skills/blob/93bfea6ac0891f593d4cfc7cfe121fbb18cac681/schemas/skill-result.v1.schema.json) · [回放清单](https://github.com/JCHENG-Robotics/jcheng-skills/blob/93bfea6ac0891f593d4cfc7cfe121fbb18cac681/replay/manifest.yaml) |
| `jcheng-benchmark` | 一份冻结的回放报告在 12 条原始记录中纳入 8 条可比较项，8 条分类一致，未声明阈值。 | A：衡量和历史记录的分类一致性，可作为试验结构参考。 [报告](https://github.com/JCHENG-Robotics/jcheng-benchmark/blob/8c7e6389636aaaa122e2491688d14dc389e4390e/evidence/benchmark_20261206_skill_replay/report.md) |
| 系统与应用 | 实验室链路由 PiPER HTTP 网关掌握执行。生态里 `jcheng-applications` 位于系统层上游，应用 README 把 lease、deadman、限位和锁存交给 `jcheng-system`。 | A：新增的结果判定可以只读复用；任务级候选继续使用既有类型、网关与权限。 [应用边界](https://github.com/JCHENG-Robotics/jcheng-applications/blob/eb7749dbe493ec244087dff26480d9faade20617/README.md) |

| 生态资产 | 已查证状态 | 可验证的用途 |
|---|---|---|
| `jcheng-devices`、`jcheng-scenarios`、`jcheng-simulation` | 设备及场景有离线声明和验证；仿真目录已有 ArmPi 与 PiPER profile，公开能力清单中的 PiPER Gazebo 示例未声明相机。ArmPi 实机基线已冻结。 | **A/C**：先用共同 mock 验证 task 与 binding，视觉迁移需要两个环境都具备等价观测。 [设备](https://github.com/JCHENG-Robotics/jcheng-devices/blob/9feed00ecc71d9648be8fd4216b994ad14807e95/README.md) · [场景](https://github.com/JCHENG-Robotics/jcheng-scenarios/blob/aa2d2114a082b7ca4e1c9f665a1d7b65614485f5/README.md) · [仿真](https://github.com/JCHENG-Robotics/jcheng-simulation/blob/020483d460d15f8952381f009b68cf859cfd16b5/README.md) |
| `jcheng-applications`、`jcheng-interfaces` | `SkillConsumerPort` 是隔离的候选契约适配器。当前仅使用本地 catalog fixture，尚未接入 CLI、linear/tree engine 或 gateway。 | **A/C**：可做 transport-free 契约对照。跨仓运行时接入须经接口评审，不能将候选 schema 当作已接受接口。 [适配器](https://github.com/JCHENG-Robotics/jcheng-applications/blob/eb7749dbe493ec244087dff26480d9faade20617/docs/SKILL_CONSUMER_ADAPTER.md) |
| `jcheng-learning`、OCU-B01 | 已有独立离线数据和策略实验。OCU 单设备数据中，最近状态跨回合检索在两个时域均输给零阶保持。h1 arm MAE 0.1306 / 0.0069 rad，h8 为 0.1612 / 0.0527 rad。 | **A**（既有实验报告，本次未重跑）：当前方法的负结果保留。跨设备动作迁移与基于失败的任务层经验都仍待验证。 [OCU-B01](../experiments/20261206-ocu-b01-retrieval/result.md) · [Learning](https://github.com/JCHENG-Robotics/jcheng-learning/blob/b1fe0b52d3d27f2faf428fd4b96ebc25c681865d/README.md) |

生态分层、单一运动权限和版本矩阵以组织的固定快照为准。引用上述历史案例只说明当时的评估范围。 [生态架构](https://github.com/JCHENG-Robotics/.github/blob/cd46dc3bf544e3616cd669b70597dfa84c7dc155/profile/README.md#ecosystem-architecture) · [兼容矩阵](https://github.com/JCHENG-Robotics/.github/blob/cd46dc3bf544e3616cd669b70597dfa84c7dc155/docs/compatibility-matrix.md)

## 04. Research Methodology

- 首轮用 GitHub 组织仓库列表找到 `jcheng-research`，读取 `AGENTS.md`、模板、索引与既有假成功实验。随后按“现有系统 → 上游源码 → 论文 → 榜单反证 → 适配实验”追踪。
- 使用 `HexaShell universal harness arXiv 2610.23479`、`RoboDojo HexaShell 89.80 rule differences`、`RoboCasa365 HexaShell 79.5`、`HexaShell URAI PiPER` 及 Code as Policies、VoxPoser、SmolVLA 主题词检索。优先固定 Git SHA、论文 PDF 正文与附录、基准维护方页面和可定位源码。
- 对照 arXiv v3 与 12 月 4 日仓库内 52 页 PDF，按实际版本分别记录模型、试次、消融和评分。公开数据不一致时保留两套口径。比较同一批试次的配对实验、榜单外部核对、作者实机报告和本地记录四种证据。
- 审查入口、Agent 回合、记录、相机几何、PiPER/FR3 适配、SAM 3 服务、公开 URAI 路由、版本、测试与许可证。选跑无模型的本地测试。完整复现实机结果需要缺失的服务版本与判定材料，适配实验另见 §11。

## 05. Literature Review

### 5.1 核心论文与实际贡献

HexaShell 检验 VLM 编程 Agent 能否通过共享的观察和动作工具完成多任务操作。仓库 PDF §3 把工具分为 4 个动作、5 个感知和 5 个状态调用。模型通过 Python cell 编排步骤，几何层处理像素和相机模型，设备适配层映射各场景控制。任务技能主要来自开发试次日志，经人工审读。相机标定、视野覆盖、可用的运动控制与足够反馈是主要前提。换任务常能沿用 API，换硬件仍需设备适配、坐标与工具参数及验证。**A**。[arXiv v3](https://arxiv.org/abs/2610.23479v3) · [仓库 PDF](https://raw.githubusercontent.com/HexaFuture/HexaShell/e063a262e97109b2c83b7000904c09b1937da83c/hexashell_paper.pdf)

| 比较 | 结果与口径 | 可以从中读出什么 |
|---|---|---|
| RoboDojo，作者公开布局 | 34 任务 × 30 回合，GPT-6-Astra 无技能 74.0%，GPT-6.2-Astra 无技能 86.2%、89.0 分。模型对比在有配对记录的 1,019 回合中净增 127（增 168、损 41，作者两侧符号检验 p < 0.001）。 | **A**：模型选择对同一任务架构影响很大。比榜单基线时仍有布局、提示与系统差异。 |
| RoboDojo，官方榜单 | 官方 11 月 30 日公告 **HexaShell*** 89.80 分 / 87.52%，不含 Open。Mixed 榜排名第一。委员会列出评测回放调参、提示词残留调参阈值及评测结果记录等问题。 | **A**：委员会发布了带规则差异的成绩。评测端结果记录与模型在执行过程中访问真值属于不同主张。 [官方榜单](https://robodojo-benchmark.com/leaderboard?bench=sim) |
| RoboCasa365 | 当前官方榜为 79.5（91.1 / 85.0 / 61.0）。作者早期同批公开试次全开技能得到 85.6，无技能 59.3，两组图片窗口也不同。79.5 的三个子项分别取原公开测试相同子项，复合未见从无技能一组取值。 | **A**：可核对当前公示数字与混合口径。README 同时描述了另一套 50 episode/任务的官方协议，榜单公示本身不说明该行已按其重跑。 [官方榜单](https://robocasa.ai/leaderboard.html) |
| LIBERO-Pro 2.0 与 RoboTwin 2.0 | 12 月 PDF 的 LIBERO-Pro 2.0 是 3,390 回合、8 个任务、每测试实例 10 个种子，作者报 75.6→90.8（宏平均）；3,090/3,390 是原始个数。同一测试实例在开发时以不同扰动抽样出现，因此主要检验新抽样。RoboTwin 相同测试回合 637/750→726/750，即 84.9→96.8。 | **A**：同版配对更有说服力，仍是作者评估。LIBERO-Pro 2.0 的先后增量中，573 个新增成功里有 322 个来自同一任务。11 月 arXiv 的 LIBERO-PRO 与 RoboTwin 开发集对照属于另一组。 |
| 技能与几何消融 | 早期 RoboDojo 1,020 回合，配对成功 667→864（+234／−37，p < 0.001）；这组在现行 RoboDojo Agent 规则下的任务技能注入不可用于合规比较。12 月 PDF 表 3 同组几何消融计 420 回合，完整系统 278 成功，仅原图 165，SAM 3 无相机模型/几何接口 169，原图和相机模型但去掉 SAM 3 及显式几何调用 256。 | **A**：几何可用性比单独有轮廓更能解释该组结果，模型可在 cell 内自行实现投影。四个全失败任务在四组里均计 0 且没有再跑。消融同时改动工具和提示，只支持组合效果。 |
| 实机 | 12 月 PDF 表 2 有双臂 PiPER-X 76/90 与单臂 FR3 41/50；Claude Opus 5.5 生成动作代码，PiPER 由 GPT-6-Astra 看图与反馈判定，FR3 由人工判定。FR3 倒物首轮 3/10，其余七次续跑后成功。PiPER 公布的适配器对应其中五项 44/50。 | **A**：证明特定条件下的作者演示，不能当作当前托盘工位、同协议首轮成功率或独立复现。11 月 arXiv 中 PiPER 执行模型记为 GPT-6.1-Terra，应随版本引用。 |

统计上，配对比只看总分更有用，仍需考虑同一任务的种子聚类、不同的任务权重和共享的评估环境。正文 §4.5 的百分比与附录 D 的原始计数使用时应带上口径，以上直接使用配对计数。仓库公开适配、配置和部分技能，原始开发试次、两个早期 RoboDojo 配置中的提示及技能、PiPER 监督器、模型训练数据等材料未随仓库发布。**A**。[仓库 PDF §4、附录 A/D/K](https://raw.githubusercontent.com/HexaFuture/HexaShell/e063a262e97109b2c83b7000904c09b1937da83c/hexashell_paper.pdf) · [代码与结果范围](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/README.md)

### 5.2 相关方法

| 来源 | 与本项目相关的机制和证据 |
|---|---|
| **Code as Policies**，方法 §III、实验 §IV、局限 §V | **A**：已展示用生成程序组合检测和控制原语，在仿真和不同实机上有任务证据。HexaShell 的可借鉴增量是跨设备的观测、执行反馈与评测工程。CaP 的 few-shot 截面不能当作本工位对照。 [论文正文](https://arxiv.org/html/2209.07753v4) |
| **VoxPoser**，§3、§4.3–4.4 | **A**：用语言推断约束、以视觉落到 3D 价值图并规划稠密轨迹，对接触任务还研究带先验的在线动力学学习。它提示可分别归因观测、规格和动力学误差。本文引用的是机制，现有工位没有对应的同协议成绩。 [论文正文](https://arxiv.org/html/2307.05973v2) |
| **SmolVLA**，§3.1、§3.3、§4.2–4.6 | **A**：从示范数据学习动作块，异步实现把推理与动作执行解耦。需要本设备的动作映射及数据，适合对照动作生成路线。HexaShell 的 LLM 回合、机器人状态验证与 SmolVLA 的动作预测可以作为不同实验变量。 [论文正文](https://arxiv.org/html/2506.01844v1) |

## 06. Repository Investigation

固定 HexaShell SHA **`e063a262e97109b2c83b7000904c09b1937da83c`**（2026-12-07）。本小节代码位置均指该版本，URAI 行除外。

| 检查面 | 源码证据与判断 |
|---|---|
| 入口与执行数据流 | `UraiSession.main` 组装设置和会话，`Episode._setup/_loop/_cell` 构造模型调用、处理多轮工具反馈并记录。计算 worker 通过本地 IPC 调宿主白名单，宿主以同步调用发给服务。模型通常每轮给一个 cell，循环也能处理同一回复多个工具调用。**A·静态**。 [会话入口](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/urai/session.py#L130-L156) · [Agent 循环](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/runtime/episode.py#L188-L277) · [宿主分发](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/kernel/host.py#L204-L228) |
| 隔离与日志 | `Kernel.start/run` 分进程、设置回合预算并记录 worker 重启，worker 用 Landlock/seccomp 与资源限额。日志分 events、states、cells、图像和最终结果，带运行设置。它的记录方式可借鉴。机器人服务此时仍是物理动作权限的实施方。**A·静态**。 [worker 启动](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/kernel/worker.py#L235-L262) · [落盘](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/runtime/records.py#L54-L115) |
| PiPER 与 FR3 的感知 | `Observation.from_packet` 解析 RGB-D、时间戳、K、`T_world_camera` 和连杆胶囊遮挡。公开实机 API 不加载 SAM 3。 `spot` 支持深度、给定平面、成对像素三种路径，并带来源、射线间距和夹角警告。 `refresh` 逐相机取图，`to_world` 重新采样，所查路径缺少对多相机帧时差与原始像素所用帧 ID 的强制匹配。**A·静态**。 [包解码](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/urai/observation.py#L45-L63) · [取图](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/urai/host.py#L129-L139) · [投影](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/vision/rgbd.py#L671-L737) |
| PiPER 运动接口与退出 | `UraiHost._plan/_execute` 基于指定观测生成预览并报告执行。 `UraiClient.execute` 发送一次后轮询状态，客户端 `timeout=None`，函数没有单独的轮询截止时间，也未核验读回 execution ID。遇到长阻塞或并行客户端，需在自己的集成端验证状态归属和截止。 `UraiSession.report` 把模型自报存入 `agent_report`，物理 `success=null`。**A·静态**；实际故障频率未知。 [URAI 客户端](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/urai/client.py#L11-L52) · [计划与执行](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/urai/host.py#L151-L171) · [结果](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/urai/session.py#L95-L106) |
| 公开 URAI 缺口 | HexaShell 要求 `/api/harness/model` 与 `/api/harness/observe`，公开 URAI main 固定于 `cfc8a131f844f5a4dc3a9722476b81dae385371e`。路由源码有普通 `/api/observe` 和草稿、预览等路由，缺上述两个扩展。仓库 README 同样记载返回 404。**A·静态交叉核对**。 [适配说明](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/README.md#L910-L921) · [URAI 路由](https://github.com/HexaFuture/URAI/tree/cfc8a131f844f5a4dc3a9722476b81dae385371e/urai/routes) |
| FR3 写入与并发 | `FrankaService` 的写入权限默认关闭，预览和执行带版本/ID、忙态、健康和起点差异检查，执行由工作线程处理，可取消并单独恢复。 `capture` 读取关节后抓相机图；观测包的时间戳、姿态和数据组合仍需在目标设备校验。**A·静态**。 [服务](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/franka/service.py#L101-L160) · [执行检查](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/real/franka/service.py#L200-L260) |
| 资源与部署 | Python 3.11 依赖清单，模型用 OpenAI 兼容或 Anthropic 接口，也可用脚本。SAM 3 需要 CUDA、PyTorch 和单独 checkpoint，`Service` 用单 worker 串行 GPU 作业。FR3 另依赖 franky-control、兼容固件与 RealSense。仿真需要各自平台版本。所查实机适配是 HTTP，未确认原生 ROS 2 action、DDS、TF2 或统一时钟契约。**A·静态**。 [配置](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/config/benches.yml) · [SAM 3 service](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/services/sam3_server.py#L510-L585) · [第三方版本](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/THIRD_PARTY_VERSIONS.md) |

维护快照为 14 个 main 历史提交，活跃更新至调研日。GitHub API 可见 4 个已关闭 Issue、0 个公开 PR、0 个 Actions workflows，未见 GitHub Release 或 Git tag。Issue #5 询问固定相机坐标和技能验证种子；12 月 7 日提交则修订部分 RoboColiseum 技能，改用回合内实测值。该提交没有给出改动后的复评结果。主仓是 Apache-2.0，派生使用须处理 LICENSE/NOTICE 和第三方条款，模型、基准资源及商用条件逐件确认。**A**。[历史与版本](https://github.com/HexaFuture/HexaShell/commit/e063a262e97109b2c83b7000904c09b1937da83c) · [Issue #5](https://github.com/HexaFuture/HexaShell/issues/5) · [LICENSE](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/LICENSE) · [NOTICE](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/NOTICE)

**离线执行结果（A，固定上游快照）**：Linux x86_64、Python 3.12.3、httpx 0.28.1，使用假模型网关、合成感知、模拟驱动和 FR3 的本地运动学服务。`tests/test_vision.py`、`tests/test_runtime.py`、`tests/test_real_urai.py` 选跑 **94 通过，1 项未选**。`tests/test_real_franka.py` 选跑 **45 通过，2 项依赖真实驱动的用例未选**。开始时缺 httpx，补装到隔离目录后首次测试另有 6 项因假网关初始化仍要求 API key 而失败。加入本地占位和 loopback 地址后复跑。URAI 端到端用例显式要求 `urai.routes.harness`，该扩展在公开依赖中缺失。上述结果覆盖测试夹具，时序和归属问题仍需目标系统验证。 [URAI 端到端用例前置](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/tests/test_real_urai_sim.py#L27-L39)

## 07. Comparative Analysis

| 候选 | 评价的同一问题 | 当前工程代价与证据 |
|---|---|---|
| 既有抓放基线 + 独立几何验收 | 是否能从同一批记录可靠判断坐实、压边、证据不足 | 固定对象和夹具可利用现有记录与几何。主要工作是冻结标签、标定版本和证据质量条件。最符合当前瓶颈。**C** |
| HexaShell 式离线任务检查清单 | 人或 Agent 能否从以往失败更快给出有证据的诊断 | 低至中。可先由人按清单比对，后续固定模型对照。技能须绑定适用配置与来源，防止直接把开发帧残差当生产常数。**C** |
| 整套 HexaShell Agent | 多对象、多任务的语义编排与试错恢复能否使用共享工具 | 中至高。需要模型服务、离线适配、记录裁决、时序/坐标接口和基准隔离。上游仿真配对的收益有证据，托盘压边的纠错能力未验证。**A/C** |
| SmolVLA 及其他动作策略 | 新对象或姿态的动作生成是否需要数据驱动 | 中至高。动作映射、训练/评测数据及本设备回放是前置条件，物理验收仍用同一个独立标准。适合后续动作策略研究。**A/C** |

以上路线没有当前工位同样本、同动作预算、同物理验收的完整成绩。相同公开仿真回合上的配对可以读方向和增量，跨榜或跨实机的数值只作背景。

在生态层面，比较确定性 recipe 与同一 recipe/技能集合上的有界 Agent。前者确定跨设备迁移基线，后者检验歧义处理和异常决策的增量。SmolVLA 的动作预测另测，保持共同验收和同设备作用域。**C**。

## 08. Critical Findings

1. **仿真榜单需要记录规则版本。** RoboDojo 官方 Mixed 赛道星号对应委员会公开的规则差异。该口径应与作者声称关闭 task skills 的公开测试并列保留。标记本身不能证明模型在执行中读到了在线真值。**A**。 [委员会榜单与规则](https://robodojo-benchmark.com/leaderboard?bench=sim)
2. **看见形状和量准工件是两层证据。** 12 月论文消融说明了相机几何的作用。真实托盘持盘后遮挡、深度失效、相机与关节不同步时，必须记录为何拒判。作品示例里三角化的 warning 仍可伴随 XYZ，本工位若遇到低置信或过时，验收端需显式降级。**A/C**。 [几何代码](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/hexashell/vision/rgbd.py#L671-L737)
3. **紧配合任务应单列。** FR3 54 条紧配合插拔已判定运营记录全失败，附录说明同一物理回合可分成多个记录；这是强相关失败信号，不能把 54 当独立试次估计失败概率。作者也指出滑移是 RoboDojo 常见失败。**A**。 [论文 §4.7、附录 K.1](https://raw.githubusercontent.com/HexaFuture/HexaShell/e063a262e97109b2c83b7000904c09b1937da83c/hexashell_paper.pdf)
4. **回合时延与控制周期分开。** 仓库论文表 24 中，RoboDojo GPT-6.2-Astra 无技能平均累计约 111.5 万 prompt token（21% 命中缓存），输出约 6,668 token，端到端中位 749 秒。本地机器人动作调度与模型回合应分离。以上是指定 RoboDojo 负载，无法作为 PiPER 工位或单次推理的时延预测。**A/C**。 [论文附录 I.5](https://raw.githubusercontent.com/HexaFuture/HexaShell/e063a262e97109b2c83b7000904c09b1937da83c/hexashell_paper.pdf)
5. **上游评测资产的公开程度有限。** 开发回合和早期技能包缺失，真实 PiPER 依赖扩展服务及监督规则。后续如果获得同版服务、冻结定标、原始试次与盲标结果，可重审整套引入的价值。**A/C**。 [实机文档](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/README.md#L894-L921)

6. **复用需要在两个维度上单独证明。** 同台机械臂更换场景可检验环境条件变化，同场景更换设备可检验 binding 适配。两者都换且缺单因素对照时，失败无法区分来自本体、可达性或观测差异。现有公开 mock、Gazebo、MuJoCo 回放与实机记录的证据类别不同。**A/C**。 [仿真仓库](https://github.com/JCHENG-Robotics/jcheng-simulation/blob/020483d460d15f8952381f009b68cf859cfd16b5/README.md)

## 09. Engineering Applicability

| 可迁移内容 | 生态位置 | 改动与成本 |
|---|---|---|
| 观测绑定帧、标定版本、物体/槽相对位姿、可见性和测量拒绝理由 | `jcheng-perception` 消费观测信息，`jcheng-skills` 保存结果和证据引用 | 先对已有录制做只读配对，能否落地取决于释放后覆盖和独立参考；按视角分别量化有效率。 |
| 拾取、持盘、释放后独立判定 | `jcheng-skills` 的结果、`jcheng-benchmark` 的回放、`jcheng-studio` 的显示 | 沿用现有字段，添加或映射质量证据前先核对 schema；候选方法先跑离线，发布前独立审查。 |
| 同一任务的设备绑定与场景复用 | `jcheng-devices`、`jcheng-scenarios`、`jcheng-skills`；使用 `jcheng-simulation`、`jcheng-benchmark` 验证 | 中等。保留任务、技能版本与验收结果语义，记录每个组合增改的绑定、配置、代码和未支持能力。 |
| 按失败模式组织技能经验 | `jcheng-research` 调研证据、`jcheng-skills` 已有版本化技能文档 | 条目明确观察点、验收条件、适用设备/夹具、验证范围和反例。用相对测量代替复制外部固定数值，减少跨场景标定成本。 |
| 将语言需求转成有类型的技能候选 | 后续 `jcheng-applications` 或仿真中评估 | 只读解释任务或生成候选，真实运动入口、能力表、lease、stop latch、执行时序继续由现有系统持有。每种新设备单独验证坐标、工具、精度与可见性。 |

适配工作量为方向估计 **C**。只读离线回放可用 CPU 和历史素材，以遮挡/时间戳/标定质量为主要变量。启动完整模型和 SAM 3 会额外引入 GPU/网络与数据治理成本。ArmPi Ultra、PiPER-X 和未来带底盘平台应各自冻结传感器与尺度基线；外部双臂工作区或 RGB-D 结果不能跨设备继承。离线验收设计可独立撤回，无运行时依赖。

## 10. Recommended Approach

1. **生态主线**。先冻结一种桌面分拣任务和技能集合，在两个设备模型与两个布局上验证复用并计量适配。以现有确定性 recipe、设备/场景声明、技能绑定和回放契约为基础。**C**。
2. **工位支线**。验证释放后托盘的独立物理判定，以现有技能结果记录执行和物理状态。若历史画面不足，保留人工复核与 `unknown`，优先量化夹具测量和持盘可见性。**C**。
3. **Agent 对照**。复用现有离线 consumer fixture，只在相同观测、技能和预算条件下比较任务分支与澄清。按开发、验证、冻结测试保存失败经验。整套上游接入暂缓，理由是绑定契约未接入、真实执行服务缺口、统一验收与复评证据尚缺。**C/D**。

## 11. Experimental Design

| 实验 | 对照与判断 | 状态 |
|---|---|---|
| [MVE-0 托盘独立验收](../experiments/20261207-hexashell/design.md) | 同一批记录比较动作完成判据与带新鲜度、可见性和几何质量校验的释放后观测。输出假成功、确认入槽召回、拒判、P50/P95 和关联证据。 | **已运行 2026-12-07**，病例级结果 [result.md](../experiments/20261207-hexashell/result.md)：14 次 curated 试次中 9 次 place，6 次执行完成，5 次假成功，0 次独立确认坐实，5 次确认未坐实；相对 20/20/10 预注册目标 **inconclusive**。第三轮分区评分 [result.md](../experiments/20261207-piper-tray-acceptance/result.md)：正式 `blind_real` **0** → 性能 **not_evaluable**；`regression` P03/P04 **2/2 TN**；`historical` 6 个真实无效观测；`synthetic` 分支 12/12、无效 9/9；先导批 2 个真实无效（1 导入、1 拒绝保留）；样本到位 **0/0/0 → not_met**；7 个分区评分回归测试通过；采样包与最小证据见 result.md。 |
| [MVE-1 跨设备与任务编排](../experiments/20261207-hexashell-transfer/design.md) | 2 设备 × 2 场景；先跑确定性 recipe 计量移植成本，再比较 Agent 对未知条件的正确处理，及冻结经验的增量。 | **确定性基线已运行 2026-12-07**，结果 [result.md](../experiments/20261207-hexashell-transfer/result.md)：4/4 组、40/40 正常用例、12/12 技能解析；共同后端仅 mock，视觉/物理未验证。Agent 对照 **未运行**（缺独立验收）。 |

2026-12-07 执行更新：MVE-1 的 2×2 确定性基线用 `jcheng-applications` 的 mock gateway、`CatalogSkillConsumer` 与 `jcheng-benchmark` 完成；同一任务图/技能版本/验收函数在四组中未做语义改动，但现有 recipe builder 不支持多对象/分类映射，场景几何也未进入运动路径，H1 仅部分成立。Agent 与冻结经验对照在独立验收可用前不启动，避免把 mock 状态或不可判的托盘结果当作成功标签。

两项实验分别检验物理后置条件和任务层复用。先冻结数据、验收口径与留出索引，再记录失败和未覆盖项。 [生态既有假成功实验](../experiments/20261206-skill-false-success/design.md)

## 12. Limitations & Uncertainties

- 缺少历史现场记录中足量、已同期独立标注的托盘入槽与槽缘样本。试验开跑前须盘点是否有足够数据，条件不足时给出 inconclusive。历史记录仅适用于对应硬件和试次；相同来源的回放结果与真实试次分开报告。
- 公开 URAI 适配依赖不完整。未跑真实 PiPER/FR3、官方基准、外部模型、SAM 3 负载或时延测量。软件测试覆盖有限，未给安全认证、可复现实机成功率或实时性结论。
- 跨设备实验的公共观测接口和共同视觉后端仍需盘点。若已有 profile 只能支持确定性 mock，结果仅覆盖语义和拒绝行为，视觉/物理性能标为 inconclusive。Agent 增量与运行成本同样待测。
- 官方 RoboDojo 委员会说明采用访问当日网页及其公开前端数据。正式评测的完整提交工件和每回合日志未取得，公开 HEAD 不能回填为比赛实际快照。
- 大模型的真实调用成本、设备时钟一致性、几何标定误差以及现有观测对紧配合行为的有效覆盖都尚无本次实测。体感不到的滑移和接触偏差仍需要独立传感或测量设计。

## 13. References

版本、读取范围与日期汇总于 [来源记录](../references/manipulation/hexashell.md)。主要来源包括 [HexaShell 固定提交](https://github.com/HexaFuture/HexaShell/tree/e063a262e97109b2c83b7000904c09b1937da83c)、[arXiv v3](https://doi.org/10.48550/arXiv.2610.23479)、[仓库内 12 月论文](https://raw.githubusercontent.com/HexaFuture/HexaShell/e063a262e97109b2c83b7000904c09b1937da83c/hexashell_paper.pdf)、[RoboDojo 官方榜](https://robodojo-benchmark.com/leaderboard?bench=sim)、[RoboCasa365 官方榜](https://robocasa.ai/leaderboard.html)、[公开 URAI](https://github.com/HexaFuture/URAI/tree/cfc8a131f844f5a4dc3a9722476b81dae385371e)及本报告各节逐项链接。

---

证据等级 **S** 为当前目标系统可复现实测，**A** 为直接原始资料或源码，**B** 为可信间接证据，**C** 为推断，**D** 为待验证假设。本次未产生 S 级证据。
