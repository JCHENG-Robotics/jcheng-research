# jcheng-research

**简体中文** | [English](README.md)

**2026-12-28 · NERO 关节限位与速度实测** — [NERO 关节限位](experiments/20261228-nero-joint-limits/README.md) 将两台 AgileX NERO 与手册对照：七个关节中有六个的控制器角度限位与手册不同，J4 限速为 180°/s，而手册为 225°/s；速度百分比不变时，后续运动会变慢。草稿；每台臂每个速度档往返一次，空载。

**2026-12-28 · TrayBench `v7.2.0` 安全审核修复、故障注入门禁与固定策略回归** — [TrayBench](experiments/20261228-traybench/README.md) 归档 2026-12-27 至 12-28 的 38 条脱敏记录（严格分列：`pre_audit_v714` 16/23、`fault_injection_v720` A1/A4/B3/B4 专项门禁验证、`fixed_v720` 单右臂四槽固定策略 **12/12** 全通且 0 自愈、中位 58.23 s）、191/191 离线回归、9 阶段跟随误差基线与分割 `shadow` 模式收口（批次 5 顶视漂移门限待重标定后恢复）。

**2026-12-26 · TrayBench 脱敏更名、三阶段工程与视觉修复及压测归档** — [TrayBench](experiments/20261226-traybench/README.md) 收录原 LabTray 体系全面更名为 TrayBench 后的当日 15 批 61 圈脱敏自动循环压测（47/61 整圈完成，单批最高 26/27）及阶段 1–3 工程与视觉修复验证（故障码解析、任务链路追踪、留出第三机独立交叉校验、A2 侧视窗居中达成 dev 48/48 与 blind 24/24 全通且 0 假阳、147/147 离线回归通过）。

**2026-12-25 · 四槽固定策略实验** — [TrayBench](experiments/20261225-traybench/README.md) 归档 A1–B2 四槽 120 轮固定版本压测（112/120 通过、114/115 下降现场核验落座、0 假阳；另披露 2 次外部相机干扰作废）及同日 `v3`–`v4.4.2` 统一链路与提速迭代状态。

**2026-12-24 · 冻结实验记录** — [TrayBench](experiments/20261224-traybench/README.md) 复核 38 条透明托盘放置记录，说明旧汇总遗漏的 7 条 A2 未通过记录如何影响统计。

**2026-12-22 · 已冻结实机案例** — [PyRUA-PiPER-X](experiments/20261222-pyrua-piper-x/README.md) 收录绿块叠红块的现场观察及六条独立判定记录。

**JCHENG 生态的调研工作区。** 面向 ArmPi Ultra 平台的文献调研、技术选型、根因分析与
预注册实验设计。本仓库产出**报告与决策，而不是运行时代码**：本目录中的任何内容都
不会被机器人导入、部署或执行。

> 状态：**Experimental** — v0.1.0，2026-12-06，计数于 2026-12-11 刷新。仓库包含
> 调研规范、报告模板和产出目录约定，以及 **28 份带日期的调研报告和 29 份实验记录**
> （18 份含 `result.md`；其余为仅设计或回放/证据目录）。近期草案覆盖 nanoAstra
> （仅仿真、已暂停的协议）、JCR-MMR-002 历史经验挖掘与整合报告（h8 上 CV 优于
> 神经网络；ACT 欠拟合）、可复现的分析场景回放（64 picked / 68 placed，逐局与
> 2026-12-03 相同）、Xiaomi-Robotics-U1、净化后的 JCR-MMR-002-AGX 指令抓取交付文档
> （检测 99.83%，实机未验证）、ERCS JCR-MMR-002 事件流、5090 π₀.₅/RL-token 与
> Jetson AGX Thor 部署记录（只读工作树审计：未训练、未加载权重、未复现指标），以及
> PixelCodePolicy（固定 SHA 的源码审查，加上数据门禁未满足的留持 MVE）。
> 早期草案覆盖 Contact Harness、Mibot-RUA / RoboDojo、Eden、RoboUniverse-10K、
> SmolVLA TensorRT、Manifold AI WorldScape 以及时间质量/时钟域。**所有报告仍是
> 草案，评审人待定；没有任何
> 报告被接受为技术、产品或硬件结论。** 仓库为公开，且不在运行时依赖图中。
> 本文为英文主文档的中文对照；如有歧义，以英文版为准。

---

## 2026-12-11 批次 —— 离线与仿真草稿

仅离线或 MuJoCo 仿真；未使用机器人、相机、DDS 域或运动。以下记录均未经复审，
也不构成已验收的技术、硬件或产品结论。

- **DTC-CRM 接触包络**（[PR #53](https://github.com/JCHENG-Robotics/jcheng-research/pull/53)，
  [结果](experiments/20261208-dtc-crm-contact-envelope/result.md)）：离线 MuJoCo 3.17
  采用实测的 128 × 86 × 44 mm 托盘和 129 × 87 mm 槽口，每侧间隙为 0.5 mm。H1 接触与起吊在 5/6 组成立，
  H2 保持滑移 0.49–0.53 mm；但 7.12 mm 搬运误差否证 0.4 mm 的 H3 门限，−3 mm 机械臂
  修正只带动托盘 0.005 mm（H4 否证）。插入为卡边失败，距槽底 2.45 mm。单引擎；
  垫面碰撞几何为近似；Gazebo 结果相反（X-002）。草稿，复审待定。
- **PiPER X 运动学身份**（[PR #54](https://github.com/JCHENG-Robotics/jcheng-research/pull/54)，
  [结果](experiments/20261208-kic-kinematic-identity/result.md)）：只读诊断。
  K1 归一化机械臂重建通过（参考数据 26,033/26,127；`1127-20` 9,600/9,600 帧有效），
  K2（独立历史位姿验证）因缺少独立的位姿或物体观测、且 `1127-20` 的相机外参与时间同步
  尚未核实而受阻。K3（指令回放验证）因控制模式、动作时序及会话初始状态未确认而受阻。该批还记录
  G1.1/G2R 与 G1.2 溯源/双臂诊断。证据固定在未合并的特性分支提交上。草稿。
- **OCM Generation-1**（[PR #58](https://github.com/JCHENG-Robotics/jcheng-research/pull/58)，
  [报告](reports/20261208-ocm-generation-1.md)）：L2 冻结场景 MuJoCo 报告。
  RGB-D 反馈 B3 将 10 个配对工况的最终水平托盘误差中位数从 4.425 mm（B0）降至
  0.677 mm（9/10 改善），但 12 项 Benchmark v2 判定全部失败，C5 入槽仍被拒绝。
  复审发现缺失的接触守卫；修订 `868e196` 关闭该路径并保留全部实测试次。仅仿真；
  草稿，复审中。

元数据计数升至 28 份报告（26 份草稿、2 份仅自评）与 29 份实验记录（18 份含
`result.md`）。没有任何报告获得独立复审。

## 持稳与托盘采样准备（2026-12-08，2026-12-10 同步）

以下数字全部来自对既有记录的离线只读审计。没有使用机器人、相机、DDS 域或运动，也都不是新的物理测量。

- **PiPER 留持 MVE**（[PR #49](https://github.com/JCHENG-Robotics/jcheng-research/pull/49)）：录制 57 次 PiPER 抓取，52 次具备连续帧与实测状态，4 次只有静态图与日志，1 次被 `studio_edits` 排除；**独立标注 0 次**，不可解析 56 次。51/51 的 DTC 观测回放不是留持回放，10+10 数据门禁未通过。没有 `result.md`，没有 C 生成；B 仍是离线基线，结论是先采集并独立标注数据。
- **标签门禁 v2**：重复物理试次（同视频哈希、窗口重叠）只计一次；可行性只统计 dev/val，确认只统计 holdout；相机总线同步需要 ≥30 个不同配对帧，p95 ≤33.3 ms、最大 ≤50 ms；主指标为抬起后 1.0 s，放置结果单列；闭合但未抬起的试次属于可观测性样本，不是负例。
- **P01 首个正例包**已准备（runbook、清单模板、双标注表、同步统计工具及自测），但**未采集**：没有会话授权，唯一一次演练是合成数据，P01 仍不计入。
- **托盘验收第 3 轮**（[结果](experiments/20261207-piper-tray-acceptance/result.md)）：正式 `blind_real` 试次 0，性能 `not_evaluable`，相对预注册 20/20/10 的到位数为 0/0/0 `not_met`；P03/P04 回归仍为 2/2 真阴性，7 项分区评分测试通过。
- **MVE-2 采样准备**（[PR #52](https://github.com/JCHENG-Robotics/jcheng-research/pull/52)）：导入器校验采集时间来源、可追溯的时钟域换算、侧向深度标定、逐帧深度序列与重复 `episode_id`；3/3 构造用例与 19/19 混合分母夹具通过，9 份 MVE-1 产物与 `b4fcb43` 逐字节一致。

以上各项仍是草案或不确定记录；没有任何评审签字。

## 离线实验结果（2026-12-07）

[HexaShell Mock 基线](experiments/20261207-hexashell-transfer/result.md)覆盖四组设备与布局，40/40 个正常用例被接受。[EvoVLA 启发的门禁](reports/20261207-evovla-stage-evidence.md)正式结论仍不确定，[托盘验收工作流](experiments/20261207-piper-tray-acceptance/result.md)暂无可评分的正式盲测试次。

## 1. 为什么需要这个仓库

生态里的调研工作与代码有相同的失效模式：结论被引用却没有来源，mock 结果被记成
硬件结果，论文摘要被当成实验评估，"已验证"失去对应的命令和日期。本仓库用流程
替代记忆：

- **[AGENTS.md](AGENTS.md)** 是调研规范（本仓库内生效）：一手来源、论文与仓库
  审查、批判性比较、项目适配、最小可行实验、S–D 证据分级、报告提纲。
- **[templates/research-report.md](templates/research-report.md)** 是规范推导出的
  固定 13 节报告骨架。
- **`reports/`、`experiments/`、`references/`** 把三类产物（结论、执行、来源）
  分开存放，各自可追溯。

该规范**仅在本仓库内适用**。日常代码、构建与部署遵循生态根目录 `AGENTS.md` 和
各产品仓库自身的规则。

## 2. 范围与边界

| 项 | 本仓库 |
|---|---|
| 层级 | **Research** — 在 L0–L4 与 OPS 之外；没有运行时仓库依赖它 |
| 输入 | 生态各仓库及其证据、公开文献、Owner 提出的问题 |
| 输出 | `reports/*.md`、`experiments/*/`、`references/<主题>/*.md` |
| 在机器人上执行 | 否 |
| 硬件访问 | `none` — 不访问设备、DDS、串口、相机或总线 |
| 运行时依赖 | 双向都无；产品仓库不得从本仓库导入 |
| 禁止 | 运动指令；参与 DDS；复制厂商源码或固件；模型权重、录包或原始视频；密钥；私有计划内容（`MASTER_PLAN_V3_PRIVATE.md`） |
| 结论效力 | 无。报告可以建议决策，但不能替其他仓库接受硬件结论 |

## 3. 目录结构

```text
jcheng-research/
├── AGENTS.md                  # 调研规范（本仓库内生效）
├── README.md / README.zh-CN.md
├── ROADMAP.md                 # 里程碑与退出条件
├── CHANGELOG.md               # Keep a Changelog 1.1.0
├── ACCEPTANCE.md              # 本仓库已验证的内容（目前仅 L0）
├── LICENSE-REVIEW.md          # 许可证状态与第三方材料规则
├── VERSION
├── templates/
│   └── research-report.md     # 13 节报告骨架
├── reports/                   # 每次调研一份报告（索引：reports/README.md）
├── experiments/               # 每个最小可行实验一个目录
├── references/                # 按主题归档的来源记录（索引：references/README.md）
│   ├── system/                # jcheng-system：安全、仲裁、运动
│   ├── perception/            # jcheng-perception：视觉、深度/TF、融合
│   ├── mobile/                # jcheng-mobile：LiDAR、SLAM、Nav2
│   ├── ops/                   # jcheng-ops：探针、看门狗、自愈
│   ├── manipulation/          # jcheng-manipulation：VLA、抓取、机械臂
│   │   └── papers/            # 本地 PDF 副本
│   └── datasets-benchmarks/   # 跨仓库：数据集、基准、赛事规则
├── scripts/
│   └── check_repo_gate.sh     # 本地与 CI 共用的门禁
└── .github/workflows/ci.yml   # research-gate
```

## 4. 环境要求

- `bash`、`git`、`grep`、`find` — 门禁是唯一的可执行产物。
- 可选：`python3`，用于 `experiments/<id>/` 内的分析脚本或 notebook。
- 本仓库不需要 ROS、GPU 或机器人访问权限。

## 5. 快速开始

```bash
git clone git@github.com:JCHENG-Robotics/jcheng-research.git
cd jcheng-research
bash scripts/check_repo_gate.sh     # 必须输出 "Repository gate OK"
```

开始一次调研：

```bash
cp templates/research-report.md reports/$(date +%Y%m%d)-<slug>.md
mkdir -p experiments/$(date +%Y%m%d)-<slug>/{data,logs}
```

## 6. 产出约定

**报告** — `reports/YYYYMMDD-<slug>.md`，每次调研一份。按主题的索引见
[reports/README.md](reports/README.md)；文件名保持平铺与日期前缀。

1. 从模板开始，保持 13 节顺序。
2. 每条关键结论标注证据等级：**S** 在本系统完成可复现实测，**A** 直接的一手
   来源或源码，**B** 可信但间接，**C** 合理推断，**D** 未经验证的假设。
3. 每个外部主张都给出链接；来源同时登记在 `references/`，记录 URL/DOI、版本或
   commit SHA、访问日期。
4. 失败的边界保持失败。合成、mock、回放结果不得写成硬件验证；未执行的实验不得
   描述为已完成。
5. 工具、权限、时间或资料受限时，必须写明研究边界。

**实验** — `experiments/YYYYMMDD-<slug>/`，包含 `design.md`（假设、Baseline、
自变量与控制变量、环境、指标、验收与失败判据、记录方式、回退策略）、`data/`、
`logs/`，执行后补 `result.md`。

**来源** — `references/<主题>/<slug>.md`，一组来源一个文件，记录 DOI 或 URL、
版本、发表或提交日期，以及实际阅读范围（全文、仅摘要、指定 SHA 的代码）。
访问受限时如实记录。主题与产品仓库一一对应：`system/`、`perception/`、
`mobile/`、`ops/`、`manipulation/`，另有跨仓库的 `datasets-benchmarks/`。按
主要使用方归档；被多个主题使用时只保留一份，并在其他主题 README 中交叉链接。
本地 PDF 副本放在 `references/<主题>/papers/YYYYMMDD-<slug>.pdf`，需核对许可
并受 5 MB 门禁约束。索引与归档规则见
[references/README.md](references/README.md)。

**永不入库**：原始录制数据、模型权重、厂商源码或固件、第三方保密材料、密钥、
私有计划内容。

## 7. 验证状态

| 结论 | 状态 | 证据 |
|---|---|---|
| 必需的文档集、规范、模板与产出目录齐备 | Verified（L0，2026-11-30） | `scripts/check_repo_gate.sh`、CI `research-gate` |
| 未跟踪密钥、模型权重、录制数据或 > 5 MB 的文件 | Verified（L0，2026-11-30） | 同一门禁 |
| 调研报告存在，采用 13 节结构并登记来源 | 28 份：26 份草案、2 份仅自评，独立评审待定（2026-11-25 至 2026-12-08） | [报告索引](reports/README.md) |
| 最小可行实验已预注册设计、数据与日志 | 29 份记录：18 份含 `result.md`，11 份仅设计或回放/证据（2026-12-11） | [experiments](experiments/) |
| 任何调研结论 | 草案，未经评审（2026-11-30） | [reports/README.md](reports/README.md)；本表不会升级报告状态 |

本仓库没有机器人硬件通路，因此不可能产生 L1–L5 机器人结果。部分实验记录的
AGX Orin 与笔记本运行是计算主机测量，不是机器人验证。细节与限制见
[ACCEPTANCE.md](ACCEPTANCE.md)。

## 8. 相关仓库

| 仓库 | 关系 |
|---|---|
| [`jcheng-interfaces`](https://github.com/JCHENG-Robotics/jcheng-interfaces) | 契约权威；报告可引用其哈希 |
| [`jcheng-system`](https://github.com/JCHENG-Robotics/jcheng-system) | 特权运行时；唯一的运动入口 |
| [`jcheng-perception`](https://github.com/JCHENG-Robotics/jcheng-perception) | L3 感知 |
| [`jcheng-mobile`](https://github.com/JCHENG-Robotics/jcheng-mobile) | L3 移动底盘 |
| [`jcheng-ops`](https://github.com/JCHENG-Robotics/jcheng-ops) | 运维与恢复 |
| [`jcheng-manipulation`](https://github.com/JerichoCheng/jcheng-manipulation) | 冻结的 v1.0.0 基线与设计记录 |
| [`JCHENG-Robotics/.github`](https://github.com/JCHENG-Robotics/.github) | 治理、文档标准、仓库分类 |

本仓库为公开仓库，已列入仓库分类（RESEARCH），但仍不在运行时依赖图中。

## 9. 许可证

MIT，见 [LICENSE](LICENSE)。引用的第三方摘录、图表版权归原作者，不受其覆盖；
见 [LICENSE-REVIEW.md](LICENSE-REVIEW.md)。
