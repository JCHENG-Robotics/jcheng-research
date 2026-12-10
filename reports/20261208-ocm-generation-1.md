# OCM-20261208-G1-REPORT

日期 2026-12-08（Australia/Perth） · 验证环境 L2（仿真） · 已完成分支验证和适用的合并后回归。

## 01. Executive Summary

**S · 冻结仿真实测。** 在冻结的 PiPER X CRM MuJoCo 场景中，渲染 RGB-D 反馈 B3 将 10 个配对工况的最终水平托盘误差中位数从末端闭环 B0 的 **4.425 mm 降至 0.677 mm**，其中 9/10 个工况改善。最差 B3 为 **7.537 mm**，Level A 为 9/10，Level D 为 4/10。四个冻结留出工况中，B3 的中位数为 **1.432 mm**，B0 为 **5.297 mm**。12 项 Benchmark v2 正式判定均为 **FAIL**，其中留出 B3 通过 Level A 合同阈值，未通过全样本 Level D 性能阈值。结果限于带虚拟标记的模型内、悬空搬运后的二维对准。

**S · 仿真复现及预检。** CRM 原版的 C4/C5 失败及 0/27 参数结果得到方向一致的复现。独立测量显示，预插入 −3 mm 指令只实现 −1.419 mm 的法兰 X 位移，托盘 X 位移 +0.0035 mm，窗口内无槽口接触样本。另一个入槽接触窗口的响应矩阵明显衰减。C5 入槽预检拒绝继续，发出 0 条插入指令。完整 C5、物理感知精度、真实机器人安全、功能安全认证、部署就绪均未验证。

## 02. Research Questions

H1/H6 比较同工况下末端跟踪与物体反馈的实际托盘误差。H2/H4 评估已掌握物体状态时，小幅命令的有效区间、方向和拒绝条件。H3 衡量虚拟 RGB-D 和 oracle 的表现差距及视觉延迟。H5 考察平滑轨迹与物体反馈的交互。机械自定心、真实摩擦扰动、触觉融合、Hybrid VLA 迁移均保留为待检验假设。

## 03. Current System Analysis

基线代码和历史原始数据来自合并提交 `5dfed381998cfe7eb64bb3f7fc70851763f95226`。在任务独立目录导出原脚本、原 XML 和原证据，使用本机已授权的只读 rjx v1.1 网格运行。三个旧脚本的输入版本固定，重跑两种引擎版本。保留历史 Gazebo X-002 分歧和 OCU-B01 检索负结果。Research #53 为独立的开放 PR。 [Simulation #23](https://github.com/JCHENG-Robotics/jcheng-simulation/pull/23) · [Benchmark #22](https://github.com/JCHENG-Robotics/jcheng-benchmark/pull/22) · [Research #53](https://github.com/JCHENG-Robotics/jcheng-research/pull/53) · [OCU-B01](https://github.com/JCHENG-Robotics/jcheng-research/tree/main/experiments/20261206-ocu-b01-retrieval)

| 原脚本指标 | 归档 3.17.0 | OCM 重跑 3.17.0 | OCM 重跑 3.3.7 |
|---|---:|---:|---:|
| C2 / C3 | 接触，5/6 起吊 | 接触，6/6 起吊 | 接触，6/6 起吊 |
| 名义起吊高度 | 116 mm 级 | 116 mm 级 | 116 mm 级 |
| C4 搬运水平误差 | 7.117 mm | 7.153 mm | 7.470 mm |
| C5 释放后水平误差 | 5.935 mm | 5.863 mm | 5.407 mm |
| C5 释放后倾角 | 2.283° | 2.282° | 2.322° |
| C5 剩余深度 | 2.445 mm | 2.443 mm | 2.383 mm |
| 27 项达标数 | 0 | 0 | 0 |
| 扫描最佳 / 中位数 | 4.981 / 10.947 mm | 4.907 / 10.875 mm | 5.027 / 9.921 mm |
| 人工初始化的几何探针，0.4 / 0.5 mm | 两轴进入 / 两轴卡住 | 两轴进入 / 两轴进入 | 两轴进入 / 两轴进入 |

3.17.0 降低了多项数值差异。C3 样本结果、0.5 mm 边界和参数扫描保留次数仍不同，当前证据不足以把差异归因于某个网格或求解器设置。历史 C4 指令跨度 154.32 mm 与实际托盘路径长度、最终到槽水平误差是不同指标。原始的几何探针直接初始化和降低托盘，只参与容差诊断。原 0.4 mm 研究阈值保持冻结。 [三组摘要及探针明细](../experiments/20261208-ocm-generation-1/data/summary.json)

**依赖审计。** Simulation #23 含 GSH 交接，KIC Simulation #24 已合并。GSH 既有传输实验以同一许可网格在 3.17.0 独立重跑。T0 为 4.625 mm，T3 smooth lift 为 0.073 mm，T4 为 2.710 mm，后者使用 oracle。OCM 的平滑关节时间律与 GSH 的笛卡尔平滑轨迹各自标记。KIC Simulation #24 支持结构关节和离线 FK，物理 TCP、grasp reference 和独立 K2 仍未解决。Gazebo/X-002 保有未等价的碰撞几何与接触可见性问题，本次未启动 Gazebo。 [GSH 交接](https://github.com/JCHENG-Robotics/jcheng-simulation/blob/3d328cd2cae9246e36a5e6170b4f2f2e811bf6d8/GSH-TO-OCM-HANDOFF.md) · [KIC #24](https://github.com/JCHENG-Robotics/jcheng-simulation/pull/24)

**现行边界。** Interfaces 正式版本 0.9.0，System RSH #159 与 Ops 安全债 #56 已合并。Skills #2/#3 为离线技能及其审计，Perception #87 为 retention 特征观察器。Studio 0.11.0 中检查了现有 Pose Gate 和运行记录，OCM 分支没有新增 UI。Ops 开立 `OCM-20261208-G1`、运行 `run-20261208T062405Z-ea20baaa`，并记录 GSH/KIC 依赖、剩余安全债与隔离范围。 [RSH #159](https://github.com/JCHENG-Robotics/jcheng-system/pull/159) · [Skills #3](https://github.com/JCHENG-Robotics/jcheng-skills/pull/3) · [Perception #87](https://github.com/JCHENG-Robotics/jcheng-perception/pull/87) · [Ops #56](https://github.com/JCHENG-Robotics/jcheng-ops/pull/56)

| 仓库 | 初始 main | OCM 分支 / 最终范围 | PR / CI / 审查 / 合并后 |
|---|---|---|---|
| Simulation | `3d328cd` | `feat/ocm-g1-object-centric-manipulation-20261208` · 冻结运行 `ae5419b`，审查后复跑 `868e196` | [#29](https://github.com/JCHENG-Robotics/jcheng-simulation/pull/29)。已合并。实际 main `3357da3` 门禁 169 通过、3 跳过，复现六个仿真批次 |
| Benchmark | `f99c578` | 同名 feat · `1230459` | [#27](https://github.com/JCHENG-Robotics/jcheng-benchmark/pull/27) 已合并。实际 main `d671a91` 门禁通过并复现 12 个 v2 结果 |
| Research | `c17936f` | `docs/ocm-g1-object-centric-manipulation-20261208` · 本报告、协议记录和汇总 | [#58](https://github.com/JCHENG-Robotics/jcheng-research/pull/58)。本地门禁通过 |
| Ops | `ecb3060` | 安全债审计合并 `80784cf`，活动记录分支 `chore/ocm-g1-activity-20261208` · `9e2b4dc` | [#69](https://github.com/JCHENG-Robotics/jcheng-ops/pull/69) 已合并。实际 main `038d69b` 门禁 9 通过。活动记录 [#70](https://github.com/JCHENG-Robotics/jcheng-ops/pull/70) 已提交 |
| Perception | `d64470b` | 只读审计 | 保留 retention / 既有录制回放。新增实现留在 Simulation 实验范围 |
| Interfaces | `cb786d3` | 只读 0.9.0 | 维持正式版合约 |
| System | `e5f1fff` | 只读 RSH | 生产授权边界无改动 |
| Applications | `e8604c1` | 只读 | 等待验证过的接触阶段守卫 |
| Skills | `93bfea6` | 只读 | 等待观测契约、失效状态和独立接管验证 |
| Learning | `e0323ee` | 只读 | 历史关节回放元数据与既有检索负结果 |
| Studio | `217f89c` | 只读 | OCM viewer 未交付 |

### 坐标与状态

右手坐标、米和弧度、齐次矩阵，`T_parent_child` 将点从 child 映射到 parent。W 与 B 在此场景重合。E 是 `link6` 法兰本体，G 是模型 `gripper_link`，与 KIC 的结构 gripper 名称只能做模型级映射。O 是托盘底面原点，S 是开口 XY 中心的夹具底部原点。相机 C 采用 optical x 向右、y 向下、z 向前。仿真时钟同一采样点计算 `T_E_O = inv(T_B_E) @ T_B_O` 和 `T_S_O = inv(T_B_S) @ T_B_O`。当前只存在实验内部表示。

记录中保留世界物体位姿、手内位姿、槽相对位姿和真值来源，估计包含时间戳、可用性、标记像素数、拟合残差、策略不确定度、平移及旋转滑移，连续有效估计可生成速度。B1 的固定手内变换推算标记为 `KINEMATIC_PREDICTION`。判定运动的接触存在是单独标记的仿真特权输入，视觉估计器的输入是实际 RGB、深度、内参和已知标记布局。

确认批 B3 共 50 个闭环检查点，均可估计。手内平移误差 p95 **0.266 mm**、旋转 p95 **0.019°**，槽相对平移和旋转的完整样本摘要保留在数据文件。以起吊保持后的手内变换为参考、1 mm 为阈值，视觉滑移标签与同步仿真真值 50/50 一致。留出批同为 20/20。帧共享轨迹，样本级一致性不能外推为独立滑移精度。策略误差边界由每个拟合的 0.35 mm 下限加两倍残差构成，非统计协方差，缺失帧无填充值。 [估计与滑移汇总](../experiments/20261208-ocm-generation-1/data/summary.json)

## 04. Research Methodology

现存资料记录覆盖 position-based visual servoing / PBVS、known-correspondence rigid registration / absolute orientation、motion cones / planar contact、in-hand contact dynamics。纳入直接涉及位姿误差、刚体配准、接触状态或模型误差的原始论文和教程。其他平台的夹爪参数、成功率及缺少可核对条件的结果未进入定量对照。原始记录未保留数据库查询式、命中数或去重过程，本文只报告参考笔记中的四个来源。

阅读范围包括视觉伺服教程的引言和控制模型、Horn 的问题定义、Motion Cones 的摘要及方法标题，以及 Kolbert 等人的摘要。后两项仅用于说明研究动机。源码调查从冻结 CRM 模型和脚本追踪观测、基准与系统接口。定量证据来自冻结协议、确认批、留出批和负控。

**S · 像素回放。** **视觉扰动复核。** 对 10 组已渲染帧执行 19 档配对回放。无扰动输出复现原物理运行。顶视外参沿世界 X 偏移 0.5 mm 时，门禁接纳 10/10，但三个混合视图帧的槽口相对 XY 误差超过 0.4 mm。仅侧视时 10/10 可估，最大相对误差 0.038 mm。该补充提供像素到姿态的诊断，C5 阶段的动态稳定性仍待验证。 [扰动与复现](../experiments/20261208-ocm-generation-1/vision-robustness.md)

## 05. Literature Review

采用由物体与槽口 3D 位姿构成的二维 PBVS。Chaumette 与 Hutchinson 的教程区分图像特征误差与三维位姿误差，提供控制方式的定义。Horn 论证了已对应点的刚体绝对定向问题。此实现用 SVD 注册，不要求四元数求解器。Motion Cones 的平面接触推送研究和 Kolbert 等人的接触动力学验证支持对接触状态和可行方向分开建模。此处的局部经验映射从真实物理步进拟合，适用范围限于所探测的命令和接触模式。 [参考与阅读范围](../references/manipulation/ocm-visual-servo-and-contact.md)

## 06. Repository Investigation

**S · 执行证据。** Simulation 的 `scripts/ocm_mujoco.py` 中 `transport_episode` 负责有界控制和终止。冻结提交为 `ae5419b4ac4657786054787684b45338c1a3d9cc`，接触中断回归为 `868e196b880e63da6da47f06964e48f9b1383316`。Benchmark 的 `tools/ocm_c4_samples.py` 读取模拟输出，主线 `d671a91` 使用套件 `ocm-c4-transport-v1` 复评 12 项结果。环境和资产条件见第 11 节。

**A/B · 源码及历史帧。** 第 3 节记录生态依赖与固定版本。Perception 检查器根据参考跨度和轮廓判定历史帧（A），该批实拍只提供二维证据（B）。第三方实现的维护成熟度及部署证据留待调查。

## 07. Comparative Analysis

B0 法兰闭环，B1 单次手内观测加固定变换，B2 oracle，B3 RGB-D，B4 oracle 加响应门禁，B5 RGB-D 加响应门禁和一次重观察。每个工况共用相同初始位姿、夹持命令、摩擦、质量、轨迹与动作预算。四个 450 ms 修正窗口最多各发出一个二维 2 mm 有界请求，IK 解还须通过关节增量检查。两侧持握接触消失、意外触槽及接触地面均可终止。误差和响应方向来自各臂声明的源。C4 用槽开口中心的水平误差和保留夹持联合判定，A/B/C/D 为 ≤5/2/1/0.4 mm。姿态角、法兰误差、相对漂移、持续时间与每次动作在证据中保留。

| 模式 | 确认批中位 / 最大 mm | 确认批 A/B/C/D，n=10 | 留出批中位 / 最大 mm | 留出批 A/B/C/D，n=4 |
|---|---:|---|---:|---|
| B0 末端 | 4.425 / 13.968 | 5/2/1/1 | 5.297 / 9.657 | 2/1/1/1 |
| B1 固定变换 | 1.136 / 9.023 | 9/9/2/0 | 2.207 / 4.071 | 4/2/1/1 |
| B2 oracle | 0.729 / 7.534 | 9/9/7/3 | 1.442 / 3.298 | 4/2/2/1 |
| B3 渲染视觉 | 0.677 / 7.537 | 9/9/8/4 | 1.432 / 3.309 | 4/2/2/1 |
| B4 oracle + 门禁 | 0.729 / 7.534 | 9/9/7/3 | 1.513 / 3.298 | 4/2/2/0 |
| B5 视觉 + 门禁 | 0.677 / 7.537 | 9/9/8/3 | 1.515 / 3.309 | 4/2/2/0 |

B3 相对 B0 的配对误差差值中位数为确认批 −3.961 mm、留出批 −4.126 mm。确认批 9/10 改善，留出批 3/4 改善。B3 的初始名义所测 5.922 mm 经四次修正降到 0.091 mm。低摩擦确认批 B2/B3 都达到四步上限，仍分别剩 7.534 / 7.537 mm。平滑与偏置也能令 B0 已接近槽心，例如留出 `held_yaw_smooth` 的 0.036 mm，B3 在同工况为 0.787 mm。以试验场景为单位给出分布和配对差值，这些预设非随机样本不足以估计部署总体成功率。 [逐场景及四分位数](../experiments/20261208-ocm-generation-1/data/summary.json)

### 消融与留出

消融对照覆盖初次固定变换、连续物体反馈、oracle、渲染观测、响应门禁、零动作漂移、重观察，以及三个 X 初始偏置下的平滑与阶跃轨迹。物体响应门禁在留出 `held_xy_smooth` 停止后，B5 约 0.952 mm，B3 约 0.186 mm。门禁保守停止的准确性代价应与限制盲目重复修正的收益并列。B5 的正式模式同时启用门禁和一次重观察，单个缺帧场景可隔离重观察，全部样本不能视为纯单因素比较。B6–B8 所需的同模型 GSH 夹持/自定心/重新抓取因子未做组合实验。还缺少滤波、图像延迟连续扫掠、不同余隙与恢复的交互。

探索运行与正式结果分开。控制代码在 `ae5419b4ac4657786054787684b45338c1a3d9cc` 提交后，原样启动确认批和 4 个明确不同工况的留出批。留出集来自同一家族的模拟参数表，尚无另一引擎、外部实验员或物理独立验证。

审查发现剩余保持窗口的持续接触守卫遗漏。提交 `868e196b880e63da6da47f06964e48f9b1383316` 修复守卫并增加回归。原冻结结果保留，同表复跑对比了 120 个去除墙钟开销的结果记录，物理和判定均一致。补丁批次校验了 128 项产物，12 项重评的指标和判定与冻结批一致。 [审查后复跑证据](../experiments/20261208-ocm-generation-1/data/review-verification.json) [冻结协议](https://github.com/JCHENG-Robotics/jcheng-simulation/blob/ae5419b4ac4657786054787684b45338c1a3d9cc/docs/OCM-G1-PROTOCOL.md)


**S · Simulation 合并后回归。** 在实际 main `3357da383968a34588124a6e4e352b8b019cc9a1` 运行门禁，169 通过、3 跳过。用 MuJoCo 3.17.0 重跑名义、确认、留出、负控、动作响应和 C5 预检六个批次，校验 128 项。排除墙钟计时后，120 条测量和判定记录与审查版一致。8 个快照的深度数组逐值一致，RGB 每个快照有 2–58 个通道值相差 1 个灰阶，估计输出与决策均一致。Benchmark 实际 main `d671a91` 对这批新产物重新评分，12 项指标及 FAIL 判定均复现。合并后的 GSH 依赖更新了接触力统计代码，证据保留实际源码指纹。 [合并后对照](../experiments/20261208-ocm-generation-1/data/main-regression.json)

## 08. Critical Findings

### 视觉与历史帧

两台固定斜视相机各 960×720、垂直 FOV 41°、理想针孔，使用 MuJoCo RGB 和配准 optical-Z 深度。每个刚体有三个互不共线的可见无质量、无碰撞标记。用颜色和深度提取球面并回算中心，配准到几何模板。保存首两次渲染的精确像素数据。观察来源为 `RENDERED_IMAGE_ESTIMATE`。仿真步长 1 ms，纠正间隔 450 ms 模拟时间，确认批两视图渲染和估计墙钟耗时中位 160 ms、p95 167 ms。0.35 s 过期负控被拒绝。当前速率、理想镜头和标记未覆盖现场运动模糊、照度、跨设备时间同步或无标记检测。

运行现有 Perception 侧视离线检查器处理四张本机历史帧。侧视参考跨度的允许差为 4 px，`side_seated` 和 `side_now` 超限而被拒绝。`sideB` 的下降量 44 px，低于 54 px 阈值。`hover1_side` 在槽上方缺少相应轮廓覆盖。数据提供二维占据和参考有效性证据。DTC 的 51 集 / 25,541 帧原本用于关节状态与回放完整性，KIC 归档仍缺少独立六自由度物体真值。本次无该历史集的有效物体姿态会话，且原始实拍帧未进入 GitHub。 [Perception 侧视工具](https://github.com/JCHENG-Robotics/jcheng-perception/blob/d64470b971099464701899d964f20a0d912223ce/scripts/side_slot_check.py) · [Retention 数据盘点](https://github.com/JCHENG-Robotics/jcheng-perception/blob/d64470b971099464701899d964f20a0d912223ce/docs/RETENTION_OBSERVABILITY.md)

### 局部可控性

每个窗口使用从完整物理抓取链重新开始的 ±1 mm 经验证水平指令、零动作响应和现场实测法兰位移。拟合 `Δp_O = J_OE Δp_E`，扣除同阶段零动作漂移。

| 窗口 | XY 奇异值 | 以 0.20 为底限的有效秩 | 拟合 RMSE | 结论 |
|---|---|---:|---:|---|
| 悬空搬运后 | 1.299 / 0.996 | 2 | 0.0001 mm | CONTROLLABLE_LOCAL |
| 预插入窗口 | 0.991 / 0.855 | 2 | 0.0371 mm | CONTROLLABLE_LOCAL，零动作 X 漂移 1.219 mm |
| 已观测槽接触窗口 | 0.316 / 0.141 | 1 | 0.0016 mm | CONTACT_CONSTRAINED |

独立的 CRM −3 mm 指令在原窗口实现法兰 `(-1.419, ~0, +1.202) mm`，托盘 `(+0.0035, ~0, +1.235) mm`。原归档的盒体 X 差为 +0.005 mm。复现窗口两侧夹持接触仍存在、无槽口接触样本，且有法兰旋转与高度变化。结合零动作漂移与 ±1 mm 局部响应，这一结果表明单次低 X 响应不能外推为所有方向无效。执行器是否饱和这一特定归因仍待独立判定。 [响应矩阵与原命令摘要](../experiments/20261208-ocm-generation-1/data/summary.json)

### C5 与恢复

C5 预检先检查连续拿取、搬运及 Level D。达到门槛时还需有效观测、位置与姿态投影包络、误差边界和正余隙。托盘外形 128×86×44 mm、69 g、5.6 mm 壁厚，模型开口 129×87 mm，侧隙 0.5 mm/侧，模型凹槽深 4.89 mm。145.68 mm 不用于新的坐标换算。完整成功仍要求模型内真实进槽、深度、接触、释放后稳定和夹爪退出。平滑名义 B5 端点为 0.813 mm，预检因 Level D 未达而终止，C5 入槽命令数为 0。原 CRM 完整失效数据单独存档。

瞬时遮挡 B5 只重观察一次，有效帧回来后用 3 次修正达到 1.177 mm。B3 在首帧丢失后保持 5.631 mm。持续遮挡、过期、两视图外参冲突、12 mm 深度偏移和开放夹爪控制均发出 0 次 OCM 修正。B5 允许一次追加观察，不包含重新抓取、入槽恢复、越过卡边或提高夹持力。 [负控与 C5 判定](../experiments/20261208-ocm-generation-1/data/summary.json)

### 基准及声明

Benchmark v2 `ocm-c4-transport-v1` 对每个观察/控制臂单独运行。适用于此 L2 模型，边界和修正次数为安全指标，所有样本通过 A 为合同指标，所有样本通过 D 为性能指标。12 个正式报告中，6 个确认批和留出 B0 未通过 Level A，留出 B1–B5 通过 A、未通过 D。尚未将 C5、Gazebo 或真实历史数据加入该基准判定。 [Benchmark Suite #27](https://github.com/JCHENG-Robotics/jcheng-benchmark/pull/27)

| 声明 ID | 假设 | 证据等级 | 结果/分类 | 证据与限制 |
|---|---|---|---|---|
| OCM-C01 | H1/H6 | S | SUPPORTED UNDER MODEL ASSUMPTIONS | 3.17.0 冻结确认批，B3 对 B0 改善 9/10，残留低摩擦失败 |
| OCM-C02 | H2 | S | OBSERVED | 16 个有界局部响应试次，−3 mm 历史低 X 响应和单独接触后有效秩下降 |
| OCM-C03 | H3 | S | SUPPORTED UNDER MODEL ASSUMPTIONS | 实际渲染 RGB-D 形成闭环。B3 与 B2 名义及集内性能接近，理想标记环境 |
| OCM-C04 | H4 | S | OBSERVED | 门禁在留出低响应窗口停止，也降低一次 Level D 结果。持续失去观测零修正 |
| OCM-C05 | H5 | C | INCONCLUSIVE | 有平滑运动与反馈的配对工况，缺少等条件夹持系统、自定心交互及跨引擎验证 |
| OCM-C06 | C5、现实 | D | NOT TESTED | C5 预检拒绝。无独立物理测量或现场操作 |

原始 CRM 负结果、X-002 与 KIC/GSH 未解决语义均保留。实际动作和再次渲染能由快照、时间戳、状态轨迹和 checksum 恢复。报告由相同模拟工作树和源码哈希生成。全部摘要及散点的输入为真实批次数据。 [试次、模型和摘要](../experiments/20261208-ocm-generation-1/data/summary.json)

## 09. Engineering Applicability

| Gate | 判定 | 范围 |
|---|---|---|
| 0 Offline Safety | PASS | 进程自有 MuJoCo 后端，零机器人连接、驱动器和后备路径 |
| 1 Repository Isolation | PASS | 四个 OCM 专用工作树，其他工作树只读 |
| 2 Baseline Integrity | PARTIAL | C4/C5 与 0/27 复现。部分 C3、探针和接触差异未定因 |
| 3 Frame Consistency | PASS | 仿真 frame、同期变换与相机来源有记录 |
| 4 In-Hand Pose | PASS | 带标记 RGB-D 模型和真值评测 |
| 5 Observation Integrity | PASS | oracle、RGB-D、预测与侧视回放分路 |
| 6 Controllability | PASS | 16 次局部动作诊断，主动门禁在留出试验触发 |
| 7 Oracle Closed Loop | PASS | 真实 MuJoCo 反馈改变指令和托盘状态 |
| 8 Rendered-Vision Closed Loop | PASS | 真实像素到估计、动作与后续像素 |
| 9 Slip / Grasp Awareness | PARTIAL | 模型内阈值一致和掉件负控。缺少真实、独立样本 |
| 10 C4 Transport | PARTIAL | 量化 A–D，严格套件性能不通过 |
| 11 C5 Insertion | BLOCKED | C5 预检阶段拒绝，完整操作未验证 |
| 12 Bounded Recovery | PARTIAL | 一次重观察。入槽/重抓恢复未执行 |
| 13 Fair Comparison | PASS | B0–B5 匹配范围内成立 |
| 14 Strict Ablation | PARTIAL | 观测、固定抓取预测、门禁、轨迹。剩余组合未覆盖 |
| 15 Independent Validation | PARTIAL | 4 个同模型留出工况。独立外部试验缺失 |
| 16 Benchmark Integration | PASS | v2 读取实际 C4 产物并保留 FAIL |
| 17 Research Integrity | PASS | 保留负结果、阈值、证据范围和未执行项 |
| 18 Runtime Safety | PASS | 分支无 System、接口契约和运行时运动授权改动 |
| 19 Concurrent Governance | PASS | 模型与其他专项分支只读 |
| 20 Evidence Reproducibility | PARTIAL | 测试 SHA、版本、模型、网格指纹和产物校验锁定。CRM 历史部分数字仍未精确复现 |

等级针对能力声明的限定范围。S 为可复现的当前仿真实测，A 为直接原始资料或源码，B 为间接证据，C 为推断，D 为待验证。

| 能力 | 证据等级 | 判定与证据范围 |
|---|---|---|
| CRM BASELINE REPRODUCED | S | PARTIAL · 失败机制与参数结果方向一致，存在历史重跑差异 |
| CANONICAL OBJECT STATE READY | A | YES · 实验内部表示与矩阵 |
| IN-HAND POSE ESTIMATION READY | S | YES · 声明的虚拟标记与 RGB-D 场景 |
| OBJECT SLIP DETECTION READY / OBJECT STATE UNCERTAINTY READY | S | PARTIAL · 模型内阈值对照。经验策略误差边界 |
| SIMULATION ORACLE FEEDBACK VERIFIED / RENDERED-IMAGE POSE ESTIMATION VERIFIED | S | YES · 各自的 MuJoCo 观测流 |
| HISTORICAL IMAGE ESTIMATION VERIFIED | B | PARTIAL · 实拍侧视轮廓与参考门禁 |
| REAL-IMAGE PHYSICAL POSE ACCURACY VERIFIED | D | NO · 缺独立计量基准 |
| OBJECT LOCAL RESPONSE CHARACTERIZED / CONTROLLABILITY GATE VERIFIED | S | YES · 带接触标签的局部 XY 与有界反馈 |
| OBJECT-CENTRIC CONTROLLER READY | C | PARTIAL · 仿真 XY，尚无六轴和完整接触控制 |
| VISUAL SERVOING CLOSED LOOP VERIFIED | S | YES · 虚拟标记、悬空搬运后的物理闭环 |
| C4 TRANSPORT LEVEL A VERIFIED | S | PARTIAL · B3 9/10 确认与 4/4 留出 |
| C4 TRANSPORT LEVEL B VERIFIED | S | PARTIAL · B3 9/10 确认与 2/4 留出 |
| C4 TRANSPORT LEVEL C VERIFIED | S | PARTIAL · B3 8/10 确认与 2/4 留出 |
| C4 TRANSPORT LEVEL D VERIFIED | S | PARTIAL · B3 4/10 确认与 1/4 留出 |
| C5 ALIGNMENT VERIFIED / C5 PHYSICAL INSERTION VERIFIED / C5 BOUNDED RECOVERY VERIFIED | D | BLOCKED · 0.813 mm，0 条插入指令，无完整阶段证据 |
| END-EFFECTOR VS OBJECT CONTROL COMPARISON COMPLETE | S | YES · B0–B5、10 配对加 4 留出 |
| STRICT ABLATION COMPLETE / INDEPENDENT VALIDATION COMPLETE | C | PARTIAL · 隔离的因子与同模型留出 |
| GSH INTEGRATION READY / KIC INTEGRATION READY | B | PARTIAL · 原 GSH 传输重跑与 KIC 结构依赖，尚无物理标定和组合验证 |
| SKILLS INTEGRATION READY / HYBRID VLA INTEGRATION READY | D | NO · 无已验证的运行时适配或新契约 |
| BENCHMARK INTEGRATION READY | S | PARTIAL · C4 真实 v2 执行，其他工作流独立判定待接入 |
| RESEARCH REPRODUCIBILITY READY | S | YES · 范围限于 OCM 3.17.0 模型、可访问的许可网格和发布证据 |
| STUDIO VIEWER READY | D | NO · 没有经验证的 OCM UI |
| POST-MERGE REGRESSION VERIFIED | S | PARTIAL · Simulation、Benchmark 与 Ops 安全债已在实际 main 验证。Research 与 Ops 活动记录仍在审查中 |
| DIGITAL TWIN PHYSICS CALIBRATED | D | NO · 接触、摩擦、槽及外参未实测标定 |
| REAL-ROBOT SAFETY VERIFIED / FUNCTIONAL SAFETY CERTIFIED / DEPLOYMENT READY | D | NO / NO / NO |

## 10. Recommended Approach

**C · 研究建议。** 仿真内保留 B0、B2、B3 的配对对照，使用已验证的观测新鲜度和接触守卫。优先补测低摩擦和接触模型的独立工况。完成 C5 包络和独立物理计量前，交付保持离线和只读。

## 11. Experimental Design

环境 Python 3.12、NumPy 2.5.5、MuJoCo 3.17.0、EGL。使用独立 Simulation 工作树，从许可资产目录建立只读 `pipelines/piper_x_mujoco/rjx/agx_arm_urdf` 链接。冻结清单保存 XML、每个网格、映射、代码、实际输出校验和及所用观察源。仿真不启 ROS 或硬件后端，批次使用外部时间预算。另起新的输出目录，保护旧证据。

```bash
git archive 5dfed381 -- scripts/dtc_crm_mujoco_c2c3.py scripts/dtc_crm_mujoco_c4c5.py scripts/dtc_crm_sensitivity.py evidence/20261208_crm pipelines/piper_x_mujoco/rjx | tar -x -C "$CRM_CHECKOUT"
export MUJOCO_GL=egl
# Below, CRM_ASSET_XML is an absolute path to the archived model with its licensed asset link.
(cd "$CRM_CHECKOUT" && python scripts/dtc_crm_mujoco_c2c3.py --model "$CRM_ASSET_XML" --out /tmp/ocm-crm-c2c3.json)
(cd "$CRM_CHECKOUT" && python scripts/dtc_crm_mujoco_c4c5.py --model "$CRM_ASSET_XML" --out /tmp/ocm-crm-c4c5.json)
(cd "$CRM_CHECKOUT" && python scripts/dtc_crm_sensitivity.py --model "$CRM_ASSET_XML" --out /tmp/ocm-crm-sweep.json)
# From OCM Simulation:
python scripts/ocm_mujoco.py nominal --controller B3 --capture --out /tmp/ocm-vision
python scripts/ocm_mujoco.py nominal --controller B2 --out /tmp/ocm-oracle
python scripts/ocm_mujoco.py response --out /tmp/ocm-response
python scripts/ocm_mujoco.py nominal --controller B0 --out /tmp/ocm-c4
python scripts/ocm_mujoco.py c5 --out /tmp/ocm-c5-preflight
python scripts/ocm_mujoco.py confirm --out /tmp/ocm-confirm
python scripts/ocm_mujoco.py heldout --out /tmp/ocm-heldout
python scripts/ocm_mujoco.py negative --out /tmp/ocm-negative
python scripts/ocm_mujoco.py check --out /tmp/ocm-vision
# From OCM Benchmark:
python3 tools/ocm_c4_samples.py --run /tmp/ocm-confirm --controller B3 --out /tmp/ocm-b3.jsonl
PYTHONPATH=src python3 -m jcheng_benchmark.cli unified --spec benchmarks/suites/ocm-c4-transport-v1.yaml --data /tmp/ocm-b3.jsonl --repository-sha ae5419b4ac4657786054787684b45338c1a3d9cc --backend MuJoCo-3.17.0 --json /tmp/ocm-b3-report.json
```

C5 模式复现预检，原 CRM 脚本复现完整失败。Benchmark 正式 FAIL 的返回码为 1，仍生成可读报告。Skills/Applications 可消费只读的估计有效性、freshness、grasp presence、观测版本、响应低与未知结果。Hybrid VLA 可提出候选技能和目标，执行准入所需的确定性状态、授权与失效处理仍归 System 和正式合约审查。Studio 的后续接入可重用 `trajectory`、`observations`、`corrections` 与 manifest 只读显示。

## 12. Limitations & Uncertainties

**D · 待验证。** 现场 6D 精度、跨引擎适用性和部署准备度仍待独立证据。以下为尚未执行的验证计划。

1. 根据 KIC 正式映射验证关节符号与零位，以独立计量确认 TCP 和真实指间间隙。用 GSH 的已知稳定方案独立实测指垫、摩擦、夹持力、拖曳与托盘质心。
2. 独立测得槽口余隙、角半径、深度与夹具坐标。验证固定侧视和顶视相机内外参、跨流相机/关节时间戳、失遮断言，以及在目标公差下的真实 6D 姿态精度。
3. 先建立与运动无关的独立真值与保留夹持数据，再按单次工作的专门批准验证局部动作响应及均衡的盲测组。硬件安全设施、现场监督、物理停止链证明、System 授权和审查为先决条件。当前工作只交付计划。

## 13. References

- [原始文献、DOI 与阅读范围](../references/manipulation/ocm-visual-servo-and-contact.md)
- [冻结试次及负控](../experiments/20261208-ocm-generation-1/data/summary.json)
- [审查后复跑](../experiments/20261208-ocm-generation-1/data/review-verification.json)
