# HexaShell — 来源记录

访问日期均为 **2026-12-07（Australia/Perth）**。同组资料保存一份。用于 [调研报告](../../reports/20261207-hexashell.md)、[托盘验收实验](../../experiments/20261207-hexashell/design.md) 与 [跨设备对照实验](../../experiments/20261207-hexashell-transfer/design.md)。

## HexaShell 与 URAI

| 来源 | 版本、日期 | 实际访问范围 |
|---|---|---|
| Gao 等，《HexaShell: A Universal Harness for Robot Coding Agents in Simulation and the Real World》 | arXiv:2610.23479v3，初版 2026-10-16，v3 2026-11-03 UTC。PDF SHA-256 `8361bddf2f400a2a541ed0f03afb56b97c0a8153074186aa0f51ef0743db613e`。 | 下载正式 PDF 与文本提取，核对正文 §2–5、表 3–6、附录 A/D/E/I/K 的协议、消融和实机。 [论文](https://arxiv.org/abs/2610.23479v3) · [DOI](https://doi.org/10.48550/arXiv.2610.23479) |
| 上游仓库附带论文 | PDF 最晚由 2026-12-04 的 `8796501` 更新，读取基线 `e063a262e97109b2c83b7000904c09b1937da83c`，SHA-256 `aa9b2cd023e102e021132c22cfd4887ef5da84c69d4e7062009f237cf10087c6`，52 页。 | 正文 §3–5，表 1–4，以及附录 A、B.3、D、E、I.5、K/K.1；用于最新配对、感知消融、成本、模型与实机核对。 [PDF](https://raw.githubusercontent.com/HexaFuture/HexaShell/e063a262e97109b2c83b7000904c09b1937da83c/hexashell_paper.pdf) · [PDF 更新提交](https://github.com/HexaFuture/HexaShell/commit/8796501) |
| HexaFuture/HexaShell | `e063a262e97109b2c83b7000904c09b1937da83c`，2026-12-07。 | Git 树、最新提交、README 新闻/协议/真实验证、适配指南 §11、依赖、配置、退出和记录、核心感知和实机适配、FR3 状态机、选定测试、LICENSE/NOTICE 与第三方版本、公开 issues/PRs/releases/workflows 状态。具体代码定位在报告 §06。 [仓库](https://github.com/HexaFuture/HexaShell/tree/e063a262e97109b2c83b7000904c09b1937da83c) · [适配指南](https://github.com/HexaFuture/HexaShell/blob/e063a262e97109b2c83b7000904c09b1937da83c/docs/adding_benchmarks_and_robots.md#11-real-robots) · [Issue #5](https://github.com/HexaFuture/HexaShell/issues/5) |
| HexaFuture/URAI | `cfc8a131f844f5a4dc3a9722476b81dae385371e`，访问时公开 main。 | README、`urai/app.py`、`urai/routes/` 目录与 observation、drafting、motion 路由源码，对照 HexaShell 要求的两个 harness 端点。未启动服务或访问实机。 [公开仓库](https://github.com/HexaFuture/URAI/tree/cfc8a131f844f5a4dc3a9722476b81dae385371e) |

## 独立基准维护方

| 来源 | 版本、日期 | 实际访问范围 |
|---|---|---|
| RoboDojo 维护方 | 2026-11-30 榜单公告；规则页 Protocol 2026.11.29。公开前端 JS `index-CvH5aL0l.js`，SHA-256 `46b63697198ff3ac8526956aed4ea89d4d6df185abbd6e9708bead24691718dd`。 | 官网公告、`HexaShell` 分数和 `Rule differences` 两项原始记录。对照 `HexaShell-Preview` 为另一条目，区分 Separate 与 Mixed。未获取评测服务器日志。 [榜单](https://robodojo-benchmark.com/leaderboard?bench=sim) · [公开网页数据](https://robodojo-benchmark.com/assets/index-CvH5aL0l.js) |
| RoboCasa365 维护方 | 榜单页显示更新于 2026-12-04。 | 当前条目类型、总分与三个子分，及上游仓库 README 对应的两套种子/episode 协议。未取得维护方的完整评测日志。 [官方榜单](https://robocasa.ai/leaderboard.html) |

## 方法对照

| 来源 | 版本、日期 | 实际访问范围 |
|---|---|---|
| Liang 等，Code as Policies | arXiv:2209.07753v4，2023-05-25。 | 正文 §III–V，方法、机器人与边界；未复现。 [论文](https://arxiv.org/html/2209.07753v4) |
| Huang 等，VoxPoser | arXiv:2307.05973v2，2023-11-02。 | 正文 §3、§4.3–4.4，3D 价值图、动力学与误差分析；未复现。 [论文](https://arxiv.org/html/2307.05973v2) |
| Shukor 等，SmolVLA | arXiv:2506.01844v1，2025-06-02。 | 正文 §3.1、§3.3、§4.2–4.6，动作块和异步推理设计；未复现。 [论文](https://arxiv.org/html/2506.01844v1) |

## JCHENG 系统依据

| 来源 | 版本 | 实际访问范围 |
|---|---|---|
| jcheng-research | `9d1813800a0e4b329698c4e01cb6ad9c0ad1cac9` | README、AGENTS、13 节模板及 `experiments/20261206-skill-false-success/design.md`。 [仓库快照](https://github.com/JCHENG-Robotics/jcheng-research/tree/9d1813800a0e4b329698c4e01cb6ad9c0ad1cac9) |
| jcheng-skills | `93bfea6ac0891f593d4cfc7cfe121fbb18cac681` | `schemas/skill-result.v1.schema.json` 及回放文件树。 [仓库快照](https://github.com/JCHENG-Robotics/jcheng-skills/tree/93bfea6ac0891f593d4cfc7cfe121fbb18cac681) |
| jcheng-benchmark | `8c7e6389636aaaa122e2491688d14dc389e4390e` | `evidence/benchmark_20261206_skill_replay/report.md`，8 条可比记录及其分母、来源和限度。 [报告](https://github.com/JCHENG-Robotics/jcheng-benchmark/blob/8c7e6389636aaaa122e2491688d14dc389e4390e/evidence/benchmark_20261206_skill_replay/report.md) |
| jcheng-applications | `eb7749dbe493ec244087dff26480d9faade20617` | README 关于应用层、HTTP/WS 与 L2 动作权限，以及隔离适配器的契约、catalog fixture 和未接入状态。 [适配器](https://github.com/JCHENG-Robotics/jcheng-applications/blob/eb7749dbe493ec244087dff26480d9faade20617/docs/SKILL_CONSUMER_ADAPTER.md) [README](https://github.com/JCHENG-Robotics/jcheng-applications/blob/eb7749dbe493ec244087dff26480d9faade20617/README.md) |
| jcheng-system 与 jcheng-perception | System `3bcc22eea93ad8e4ffe9d7963630b2194239383f`；Perception `7a496cf84fc38b06231abc9cf4a55cf38980ffb0` | 公开托盘成功、复试失败记录，透明托盘深度限制与顶视已知矩形观测。 [成功记录](https://github.com/JCHENG-Robotics/jcheng-system/blob/3bcc22eea93ad8e4ffe9d7963630b2194239383f/deploy/piper-cell/evidence/20261201_pick_place/README.md) · [复试失败](https://github.com/JCHENG-Robotics/jcheng-system/blob/3bcc22eea93ad8e4ffe9d7963630b2194239383f/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/README.md) · [感知 README](https://github.com/JCHENG-Robotics/jcheng-perception/blob/7a496cf84fc38b06231abc9cf4a55cf38980ffb0/README.md) |
| 组织架构、契约兼容与平台范围 | `cd46dc3bf544e3616cd669b70597dfa84c7dc155` | 组织 README 的平台证据范围、单一运动权限、分层与兼容矩阵。 [架构](https://github.com/JCHENG-Robotics/.github/blob/cd46dc3bf544e3616cd669b70597dfa84c7dc155/profile/README.md#ecosystem-architecture) · [兼容矩阵](https://github.com/JCHENG-Robotics/.github/blob/cd46dc3bf544e3616cd669b70597dfa84c7dc155/docs/compatibility-matrix.md) |
| jcheng-devices、jcheng-scenarios、jcheng-simulation | Devices `9feed00ecc71d9648be8fd4216b994ad14807e95`；Scenarios `aa2d2114a082b7ca4e1c9f665a1d7b65614485f5`；Simulation `020483d460d15f8952381f009b68cf859cfd16b5` | 公开 README 的设备、场景和仿真声明、证据限制、支持后端及传感器 profile 范围。 [设备](https://github.com/JCHENG-Robotics/jcheng-devices/blob/9feed00ecc71d9648be8fd4216b994ad14807e95/README.md) · [场景](https://github.com/JCHENG-Robotics/jcheng-scenarios/blob/aa2d2114a082b7ca4e1c9f665a1d7b65614485f5/README.md) · [仿真](https://github.com/JCHENG-Robotics/jcheng-simulation/blob/020483d460d15f8952381f009b68cf859cfd16b5/README.md) |
| jcheng-learning、OCU-B01 | Learning `b1fe0b52d3d27f2faf428fd4b96ebc25c681865d`；Research `9d1813800a0e4b329698c4e01cb6ad9c0ad1cac9` | 已有学习能力范围、单设备检索结果的表格、测试分组及限制。 [Learning](https://github.com/JCHENG-Robotics/jcheng-learning/blob/b1fe0b52d3d27f2faf428fd4b96ebc25c681865d/README.md) · [OCU-B01](../../experiments/20261206-ocu-b01-retrieval/result.md) |
