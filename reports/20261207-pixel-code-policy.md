# PixelCodePolicy 对 JCHENG-Robotics 的技术调研

> Report status: **draft**. Date: 2026-12-07（Australia/Perth）。  
> Author: Codex. Reviewer: pending.  
> Decision this informs: JCHENG 是否应引入从示教生成可审计代码的工作流，以及第一项验证放在哪一层。  
> Research boundary: 论文全文与附录、上游固定 SHA 的源码审查、三个上游包的 CPU 接口冒烟，以及生态本地 Git 跟踪快照和既有证据。PiPER 留持 MVE 尚未执行。无相机、DDS 或机械臂会话。

## 01. Executive Summary

**建议吸收“示教 → 可审计的候选观察器 → 同集回放比较”这套流程。首个问题是 PiPER X 抬起后是否仍抓着同一个托盘或盒子。** 生态已经具备留持观察器、离线技能消费契约、示教回放和基准链。当前直接阻塞项是独立标注的在手序列。优先用现有观察器建立真实回放基线，再决定是否花预算生成另一版。同等误判率下，Agent 版本只有提升确认覆盖率或缩短判断时间才值得维护。**[A/C]**

作者的 15 项实机测试与 RoboTwin Clean-to-Clean 支持继续研究这种策略。上游公开包能运行，论文级从数据到评分的复现材料仍有缺口。外部实机结果、上游合成接口测量、JCHENG 离线证据分别对应各自的条件和结论。**[A]** [R1–R3、J1–J3 见来源登记](../references/manipulation/pixel-code-policy.md)。

| 决策 | 建议 |
|---|---|
| 借鉴优先级 | 高。吸收观测证据、阶段后置条件、失效诊断和示教来源记录 |
| 最小复现 | 中。先核查留持标签，再跑既有传统观察器与一版 Agent 候选的配对回放 |
| 整仓引入 | 暂缓。公开入口接收作者平台的双臂末端表示，整合成本高于先验证观察器 |
| SmolVLA | 继续独立评估。后续可在同一闭环任务、同一安全与执行条件下对照 |
| 当前交付 | 调研草案、来源台账、[MVE 设计及门槛](../experiments/20261207-pixel-code-policy/design.md) |

## 02. Research Questions

1. 上游公开了生成流程、已拟合程序、执行入口和作者评测的哪些部分？从头复现的缺口在哪里？
2. 性能收益在怎样的演示、观测、动作空间和候选选择条件下成立？换设备、光照、视角及对象后，什么先失效？
3. 生态里哪些仓库已经覆盖相同能力？哪一项吸收可以用现成数据链验证，并保留物理结果与执行状态的边界？
4. 手工规则、Agent 生成的程序与 SmolVLA 应怎样比较，才能区分算法收益与样本、动作表示、原生规划器的收益？

范围是固定工位的普通物体操作及跨设备迁移评估。首个试验只输出离线观察判定，预算和门槛在设计中单列。

## 03. Current System Analysis

下表采用读取时可取得的本地 `origin/main` 跟踪快照。证据状态来自所引文件。

| 现有资产 | 与本研究直接相关的事实 |
|---|---|
| `jcheng-perception` `36c2917` | `retention.py::observe` 已有时间窗、身份、遮挡、位移和状态验证。28 项专项测试来自合成窗口/ArUco 图像。最新留持文档列出的历史材料主要是静态图、未标注 PiPER 数据及不同机体 AR5 数据，缺少带标签的 PiPER 在手序列。**[A]** [J1](../references/manipulation/pixel-code-policy.md#j1-jcheng-感知与系统) |
| `jcheng-system` `0db8566` | PiPER 主线记录有受监督动作与抓取证据，也有落座失败、TCP 与放置精度缺口。夹爪 close travel 衡量闭合行程，抬起后物体留持需要外部观察。系统拥有 lease、deadman、限位和停止锁存，现有学习意图准入按设备关节序和限幅检查。**[A]** [J1](../references/manipulation/pixel-code-policy.md#j1-jcheng-感知与系统) |
| `jcheng-learning` `f345c23` | Own-real PiPER 51 集／25,541 帧的观察回放有 51/51 集记录，证明字段及测量状态可读。正式 SmolVLA 在 50 集训练、1 集 388 帧评估上得到关节 action MAE 0.1680 rad，既有报告判定 Inconclusive。训练和回放均缺本任务的留持标签。**[A]** [J2](../references/manipulation/pixel-code-policy.md#j2-jcheng-数据学习与回放) |
| `jcheng-skills` `d2985dc` 与 `jcheng-interfaces` `0dc7f73` | 已有 `verification.verify_retention` 定义，技能库支持 mock、传统离线与哈希固定的 replay；Skill Consumer v1 已被接口 Owner 接受为 schema。新观察证据有现成消费方向，后续仍需按已发布的契约版本评审运行时准入。**[A]** [J3](../references/manipulation/pixel-code-policy.md#j3-jcheng-技能消费和场景基准) |
| `jcheng-applications` `48419e7`、`jcheng-scenarios` `aa2d211`、`jcheng-benchmark` `8955d47` | 现成 SGC 复跑以单个 trial group 的 4 条历史记录打通场景、消费、技能回放和基准，保留了 place 失败。托盘代理直接提供管线证据，试剂管/架的真实成功语义尚未测量。**[A]** [J3](../references/manipulation/pixel-code-policy.md#j3-jcheng-技能消费和场景基准) |

PiPER 与 ArmPi 在机体自由度、相机位姿、夹爪单位、TCP 与观测时效上不同。ArmPi 腕部 TF 依据总线实测关节、FK 和手眼标定，源观测缺失时拒绝。直接给作者 RAW16 的空闲臂补值会掩盖这些语义差异。**[A/C]** [J1、J4](../references/manipulation/pixel-code-policy.md)。

## 04. Research Methodology

- 第一轮定位 `PixelCodePolicy Jianghanxiao`、`Discovering Simple Visuomotor Programs`、`2611.40331`。阅读全文 §I–V、表 I–III、附录 A–C（含完整提示词与 RoboTwin 每任务表），逐行重算表 S3 的均值及胜平负。以论文和提交固定的源码作主要证据。
- 第二轮检查 `fit.py`、`real_world`、`robotwin`、`RoboTwin Clean-to-Clean`、`Claude exploration`、`independent replication`。核对公开 API 目录树、历史、issue、PR、tags、releases 与许可证。代码抽样覆盖 loader、示教读取器、真机两种策略、RoboTwin 一种策略与更新后的 Push-T 评测入口。
- 第三轮检查 `retention observer`、`offline historical replay`、`Skill Consumer v1`、`SGC closure`、`SmolVLA M2`。优先对照生态源码/数据记录，避免用早期路线图覆盖后续证据。
- 三个固定版本包用灰帧做 CPU 冒烟。采信范围是参数完整性、接口和调用行为。复现论文成功率及 JCHENG MVE 需要各自的数据、平台和评测准备。可定位来源、日期及链接见[来源登记](../references/manipulation/pixel-code-policy.md)。

## 05. Literature Review

**方法。** Jiang 等人的预印本研究少量示教如何生成可执行的视觉运动程序。每任务 50 段示教，实机 15 Hz，提供 RGB、实测状态、动作目标。Agent 将相同阶段按抓取、释放、姿态和视觉效果对齐，再推导 HSV/模板/光流等特征、运动拟合和任务状态。拟合参数可以是岭回归、示教混合或基于当前物体位姿变换的近邻轨迹。策略预测 16 行末端目标，实际执行前缀视任务而定。原流程中 Agent 用示教进行离线开发，验证示教参与选择代码结构，最终用全部开发示教重拟合参数。随后从三个独立生成的策略中按验证 rollout 选一个，再在独立测试布置评估。**[A]** [R1、R2](../references/manipulation/pixel-code-policy.md)。

| 作者结果 | 证据解释 |
|---|---|
| 真机 15 项 × 20 次，PCP 84.7%（254/300），微调 π₀.₅ 41.7%（125/300） | 同任务同初始布置，支持比较所测策略栈。设置涉及 ALOHA、YAM、xArm，15 项有定量数据、16 项描述。公开表只有每任务汇总，无法重建逐布置配对差异或不同生成随机性的统计区间。**[A]** |
| RoboTwin 50 项 × 100 个标准可行场景，PCP 78.24%，π₀.₅ 70.66%，DP3 55.24%，ACT 29.74%，DP 28.04% | Clean-to-Clean，任务专用程序与跨 50 任务协同训练的 π₀.₅ 比较。PCP 28 胜、4 平、18 负；例如 Place Dual Shoes 32% 对 70%，Turn Switch 32% 对 52%。原生末端规划器、状态/动作表示与深度输入存在差异。**[A]** |
| Small-pin 1／10／50 段示教得到 0／10／19 次成功（各 20 次） | 单任务剂量对照支持示教多样性的重要性。单新示教用于已有策略适配到个别新照明/颜色，字母任务另用文本修改；重训反馈中的打结 0% → 55% 是单独探索。**[A]** |
| CPU 每次策略调用 <19 ms | 测于 Ryzen 9 7950X，排除了低层控制、运动规划。13 项 ALOHA 被选程序的生成均值为 3.8 小时、1.12 亿 token；π₀.₅ 微调均值 7.4 小时，设备、工作和预算不同。**[A]** |

同布置的实机对照和仿真的大规模汇总足以支持在固定工位做派生验证。论文缺少规模一致的手编 OpenCV/状态机对照，缺少直接隔离 Perceive／Plan／Move 每个组成的系统消融，也缺 Clean-to-Randomized、正式跨机体迁移或 Pi 5 性能结果。很难据此单独归因给 Agent、自带规划器或输出空间。**[A/C]** [R1、R4](../references/manipulation/pixel-code-policy.md)。

Code as Policies 通过语言模型组合已有观察与控制接口。Pixel Code Policy 的增量是从示教中寻找像素特征和细粒度运动映射。Diffusion Policy 和 SmolVLA 在连续动作学习与多任务表示上提供不同的归纳偏置。对应论文的数字有各自评价分布，统一比较需要同样的观察、动作权限、规划器和预算记录。**[B/C]** [R4–R7](../references/manipulation/pixel-code-policy.md)。

## 06. Repository Investigation

上游固定提交 `40cc4d5e27d2d4557546d7d0b4d50d5721dd3703`。目录树包含 14 个公开实体任务包、4 个实体适配包、50 个 RoboTwin 包及 5 个后续仿真包。两项实体部署程序未公布（Knot Tying 与 Coffee Preparation）。公开版 Python 基线为 3.10，NumPy 1.23.5 / SciPy 1.15.3 / OpenCV 4.11.0.86，另用 Pillow、按需 scikit-image，读示教需 Zarr <3。提交时可见五个 commits、零 tags、releases、issues 和 PR，目录无 CI/test suite；有专用冒烟脚本。MIT 附版权/许可声明，外部数据和模拟器按各自许可复核。**[A]** [R2](../references/manipulation/pixel-code-policy.md)。

| 入口/符号 | 源码实证及边界 |
|---|---|
| `scripts/make_task_prompt.py::main` | 只替换路径并附技术接口，无固定生成后端或选拔流水线。论文用 GPT-6.1 Sol Ultra，Toast 用 GPT-6.2 Sol。新探索的 Claude 环境及结果单列。 [源码 L20–33](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/make_task_prompt.py#L20-L33) |
| `pixel_policy/demonstrations.py::_open/iter_episodes` | 只读 Zarr，校验集边界、对齐行数、dtype 和 RAW16 形状，RGB 按 episode lazy 读取，顺序访问用每视图两块缓存。行对齐还需要上游采集同步来保证。RoboTwin 附录使用下一帧实测末端状态作为监督，实机版使用已记录目标。 [源码 L38–54、L97–137](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/pixel_policy/demonstrations.py#L97-L137) |
| `pcp_runtime.load_bundle/make_observation/check_actions` | 校验声明参数哈希后动态执行 Python、向 `sys.path` 加包目录，作者要求每进程一个策略。适配 RGB 320×240，校验 state/action 的 shape、有限值、单位四元数与夹爪域。包参数哈希和格式校验覆盖不了代码执行权限、采集时效、关节限位和动作可达性。压缩参数恢复使用固定临时名，分享可写目录并行加载应由上层隔离。 [源码 L47–105](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/pcp_runtime.py#L47-L105) · [L108–178](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/pcp_runtime.py#L108-L178) |
| `run_policy.py::main` / `check_policies.py::check` | runner 可喂 NPZ 或灰帧，检查动作形状并发出回调；默认执行前缀 16，不自动读取任务前缀，使用者需提供正确值。每包子进程汇报加载或 decision 异常；批量脚本的退出门槛是所有包加载成功。 [源码 L58–121](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/run_policy.py#L58-L121) · [校验 L28–59](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/check_policies.py#L28-L59) |
| `Reveal Ball::FeatureState.update/Policy.predict` | HSV 提特征、双向 LK 光流、匈牙利匹配维护身份；检查最近一次可靠观测、手离场、对象稳定再开始动作。动作反馈、阶段结束与任务效果分字段；前缀 1。 [跟踪 L120–211](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/reveal_ball/policy/policy.py#L120-L211) · [推进 L439–505](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/reveal_ball/policy/policy.py#L439-L505) |
| `Small-pin::Features.extract/Policy.predict` | 在特定 ROI 找夹具模板及针轴，用空/占据图块判别视觉效果，再选示教与几何调整。可在证据不足时返回保持、记录预算与原因，也存在继续已承诺动作序列的任务逻辑。前缀 4，末段终止理由与物理座入判定要分别看。 [特征 L47–128](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/small_pin_insertion/policy/policy.py#L47-L128) · [推进 L567–653](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/small_pin_insertion/policy/policy.py#L567-L653) |
| `Stack Blocks Two::Policy._effect/_advance/predict` | 从颜色轮廓、测量姿态、附着年龄推断阶段效果，使用回归与姿态插值。RoboTwin 默认将 16 个目标交给原生流程。 [源码 L216–350](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/robotwin/stack_blocks_two/policy/policy.py#L216-L350) |
| `claude_exploration_setup/push_t/eval_pusht.py::run_worker` | 后续模拟任务有公开环境脚本，观察仅为 RGB + pusher position；特权状态进 log/评分。模拟任务用另一个 runtime 和任务专用动作结构。作者 99.0%（495/500）与 LeRobot 引用的 65.4% 指定各自来源，仍应同环境同 seed 重跑。 [源码 L34–110](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/claude_exploration_setup/push_t/eval_pusht.py#L34-L110) |

**公开物料。** 拟合制品、提示词和最终策略具备。完整原始实机示教、三个候选、统一主论文硬件/RoboTwin 评测桥和候选验证记录在已审查的发布树中未找到。目录存在一个 `robotwin/turn_switch/policy/fit.py` 例外，该文件依赖未在公开通用读取器中看到的 helper，尚未证实能从公开数据重建成品。**[A]** [R2、R3](../references/manipulation/pixel-code-policy.md)。

**实际接口冒烟。** 本机 Python 3.12.3 / NumPy 1.26.4 / OpenCV 4.6.0 / SciPy 1.11.4，三个独立进程各用灰帧和参数/中性状态跑 3 次调用，前缀 1／4／16。Reveal Ball、Small-pin 与 Stack Blocks Two 均加载、通过声明参数哈希校验并返回符合接口的动作，退出码均 0。灰帧可能只走等待或保持分支。此处不据 3 次调用的时间推导性能预算。**[A]** [执行记录](../experiments/20261207-pixel-code-policy/logs/upstream-synthetic-smoke.jsonl)。

## 07. Comparative Analysis

| 方案 | 适用问题 | 隐含成本与比较条件 |
|---|---|---|
| 现有传统留持观察器 | 有固定工位、可追踪标志及可解释的阈值 | 已有实现，成本集中在数据、标定与标签；作为第一基线 |
| Agent 生成的像素观察器 | 在反光、光照变化、局部遮挡下，从示教寻找更稳定的特征 | 要付 Agent 调用、代码审阅与调参成本；同一相机输入、姿态与标签比较，单列带额外视图的变体 |
| 整体 PCP 视觉→末端动作策略 | 任务、相机和机器人配置稳定，可独立对照末端闭环 | 需要本机示教、动作转换或重拟合、设备专用约束、调度、观测与停止行为审计；目前不进入实验最短路径 |
| SmolVLA + 双摄感知 + 受约束执行 | 后续要统一多物体、多阶段，或明确比同一任务的连续动作策略 | 当前 M2 的 offline MAE 仅基于示教分布。公平比较用同任务闭环，而且分别计量训练、决策时延和真实结果 |
| 固定轨迹/夹爪行程的诊断对照 | 判断额外视觉信息带来的增量 | 记录它何时会把已闭合或轨迹走完当成结果；只作离线代理对照 |

首轮比较只研究“物体是否仍在手”。用同一输入和标签将现有观察器与一版候选配对，能把 Agent 特征选择的增量与系统基础设施区别开。**[C]**

## 08. Critical Findings

1. **离线生成的成本与上线调用成本是两笔账。** 三候选和 1.12 亿 token 的生成规模会影响复做成本。当前样本覆盖不足时，追加 Agent 轮数很难回答是否真的改进。**[A/C]** [R1](../references/manipulation/pixel-code-policy.md#r1-论文)。
2. **明确的阶段代码仍会沿最后可靠特征或已承诺段继续。** 机体更换、校准漂移、腕相机看不到同一物体、特征跨遮挡被误关联，都可能让合理的局部逻辑输出错误目标。保留身份、时效和未知状态，比复制整段动作更贴合现有事故证据。**[A/C]** [R2、J1](../references/manipulation/pixel-code-policy.md)。
3. **接口烟测可以用灰帧通过。** 数值有效的 RAW16 块、命令已发、末端到位和实物留持是四件可单独记录的事。15 Hz 目标序列每 16 行重观测意味着名义上约 1.07 秒一次决策，前缀 1/4/16 对遮挡与误差的暴露不同。**[A/C]** [R1、R2](../references/manipulation/pixel-code-policy.md)。
4. **对照有利也有负例。** 表 S3 重算 28 胜、4 平、18 负，任务差异大。若现有留持规则在同一匿名 holdout 上覆盖率与误判率相当，Agent 版本没有足够维护理由。**[A/C]** [R1](../references/manipulation/pixel-code-policy.md#r1-论文)。
5. **跨场景应验证可迁移组件。** 相同的后置条件、风险拒绝与 benchmark 字段有望复用；ROI、颜色、设备单位、标定、夹具几何和容差是不同配置的观测/标定参数。跨设备收益仍是 **[D]**。

## 09. Engineering Applicability

| 层或仓库 | 建议吸收项和工作量判断 |
|---|---|
| `learning` / `teleop` | 从已有 native episode、采集清单和回放导出只读观察窗口；保留帧源时间、实测状态、独立标签、哈希和切分。示教后的可审阅提案记录提示词、代码、拟合及环境版本。工作量主要随取数与标注变化。 |
| `perception` | 复用已实现 `retention.observe` 做 B0。候选先仅探索视觉特征与时间融合；保留对象身份、遮挡、观测年龄、validity、原相机标定及证据帧。固定机位优先；加腕部视角是独立预注册变体。 |
| `skills` / `interfaces` | 通过既有 `verification.verify_retention` 语义消费 `retained / not_retained / unknown`，明确执行态、物理后置条件与证据来源。观察 schema 或 admission 映射要在有重复需求及证据后由接口仓库评审。 |
| `scenarios` / `applications` | 场景拥有成功语义。应用在后续经过准入时消费后置条件，安排复测、停止或受系统约束的重试。遮挡应得到可追踪的未知原因，托盘留持与落座分别验证。 |
| `system` / `devices` | 保持 system 执行权和设备源，配置匹配 arm profile、TCP、工作区、时效及夹爪单位。RAW16 到单臂还涉及坐标变换、受约束 IK、采样、失败反馈和动作准入，工程成本高，第一阶段无需转换。 |
| `benchmark` / `simulation` | 用相同片段做配对回放，模拟干扰单列。采集/对齐、推断、应用接收时延分开，含 p95/p99 与 CPU/RSS。仿真使用独立真值评分，保留 recorded/synthetic/simulated 来源标签。 |
| `studio` / `ops` | 可展示帧级证据、分阶段判定和拒绝原因；健康监测继续负责数据源新鲜度，供回放诊断。首轮用报告和现成统计即可。 |
| `mobile` / 冻结基线 | 矿石分拣先测停稳后工位内的后置条件，底盘姿态和非均质物体增加变因。ArmPi 冻结基线提供历史对照；对 ArmPi 与 PiPER 分别绑定机体和标定。 |

迁移顺序以验证所需资源为准。固定 PiPER 工位先测抬起留持；商超可用结构化台面与留持/到位语义再验证；矿石的分类与抓取对象定位仍需独立感知对照，导航和机体运动使图像关系改变。实验室场景中，托盘或空盒的观察结果仅能支撑同一物体后置条件，场景目录中真实容器/插槽的验收条件各自保留。**[C/D]** [J1–J4](../references/manipulation/pixel-code-policy.md)。

## 10. Recommended Approach

1. **采用现有资产先做数据可用性门槛。** 用学习回放和留持记录逐集筛查，确认对象标注、RGB/测量对齐及失败样本。可用标签不足时，结论保持 Inconclusive；按既有合规流程补齐受控录像或走授权采集。
2. **做一次小范围生成。** 基线使用已有留持观察器，候选只允许读同一窗口，以纯函数/显式状态和结构化理由输出。冻结数据与评估后再做留出比较。首轮预设 1 个开发候选，后续若增加候选，用独立验证集选定并记录人工时间和 token。
3. **按结果决策。** 候选在同条件下表现可比较且改善覆盖/判断速度才进入技能证据评审；否则维持规则基线。全包接入、将 RAW16 接到运动运行时、使用整体 PCP 替代 M2 均缺当前证据。单臂动作策略和应用分支需另立实验并排入既有准入流程。

## 11. Experimental Design

**Status: Planned / Unverified。** 在固定 PiPER 托盘/空盒上，A（夹爪行程代理，诊断）→ B（已有传统视觉留持观察器，主比较）→ C（Agent 生成的一版时间视觉候选）。原始观测、设备和标定分割、标签、模型归因及延迟预算在[实验设计](../experiments/20261207-pixel-code-policy/design.md)中锁定。10 正/10 负片段可做可行性筛查。进入更高置信的下一轮，要求独立分组、至少 60 个负试次、零误确认、正样本确认率和时延门槛同时通过。出现 `SLIPPING`、`NOT_HELD` 或未知，不把物理留持记为通过。灰帧冒烟与该 MVE 是不同实验。**[D]**

## 12. Limitations & Uncertainties

- 截至 2026-12-07，找到的 PCP 定量结果来源是作者论文或其发布仓库。本次未找到同条件的独立复现；未复跑主论文真机、RoboTwin、Push-T 或重新生成策略。
- 仅抽样三个上游包实测，使用本机已安装库，未按作者 Python 3.10 依赖做完整矩阵。验证试次日志及 Agent 总费用未公开到可核算范围。
- 真实留持试次的标签、时间窗口可判性、失败样本数、Pi 5 延迟、固定相机可见性和跨设备泛化均待测。15 Hz 与 7950X 时间应当作作者设置的参考数。
- 本次未接触机器人，也未查看私有原视频。生态的本地 Git 跟踪快照仅用于判断已知能力，报告保持草案。

## 13. References

完整 URL、版本/提交、访问范围与日期见[来源登记](../references/manipulation/pixel-code-policy.md)。主要来源为 [Pixel Code Policy arXiv v1](https://arxiv.org/abs/2611.40331v1)、[固定源码](https://github.com/Jianghanxiao/PixelCodePolicy/tree/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703)、[项目页](https://jianghanxiao.github.io/pixel-code-policy/)以及生态的感知留持、数据回放、技能消费与 SGC 基准记录。

证据等级 **S** 当前目标系统可复现实测 · **A** 直接一手证据（限对应场景） · **B** 可信间接证据 · **C** 工程推断 · **D** 未验证假设。本调研没有新增 S 级结论。
