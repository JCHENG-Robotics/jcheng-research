# ERCS / JCR-MMR-002 event stream — owner working tree (3090)

- **类型**：本人工程工作树审计（只读；未构建、未运行、未接触 JCR-MMR-002 硬件）
- **访问日期**：2026-12-03
- **来源**：`ums-xu@192.168.5.3:~/ERCS/`（25 G 工作区；其中 `checkpoint/` 18 G 未读）
- **快照**：`3P1_renew/phase1-piperx-absorb/3090/ERCS/`（`README.md`、`docs/current/` 23 篇、
  `contracts/{crosslayer,nrp}`、`decoupling/`、`baseline/`，共 2 MB），SHA-256 见
  `phase1-piperx-absorb/manifest/3090.sha256`
- **代码版本**（bundle 归档，**未导入任何仓库**）：
  - `jcr-mmr-002-control-r366-sdk` @ `c27889d77971b69dce65412d411c279ade23fa35`，分支 `n1-bridge-hardening`
  - `lerobot-jcr-mmr-002` @ `b18a2cf823441196473d916b4f2dc0d72b0e2165`，分支 `n4-pi05-checkpoint`
    （其 `origin` 是本地 `~/ERCS/lerobot`，即 huggingface/lerobot 之上的分叉）
- **阅读范围**：`README.md` 全文、`docs/current/` 全部文件名、`S1_EVENT_STREAM` /
  `S2_EVENT_INGEST` / `EPISODE_HANDOFF` / `MEDIA_CONTRACT` 正文、`contracts/` 与
  `decoupling/` 目录树。**未读** `docs/current/` 其余 19 篇正文、`checkpoint/`、
  `jcr-mmr-002-control/`、`tjyx-jcr-mmr-002-control/`（只读交付基线，私有源 `git.intretech.com`）。

## 事实

- 自述状态（2026-12-02）：**JCR-MMR-002 R3.6.6 仍为 `PREQUAL / TARGET_REQUIRED`**；S1/S2
  软件与仿真通过，**实机 / 相机 / 跨机未验证**。
- 契约编号：JCR-MMR-002 Native API `3.5.0`、native contract `7`、wire `31`、ROS2 contract `9`。
- 分层：`JCR-MMR-002 control service`（Lease / Safety / 动作准入 / 执行反馈 / **Episode 真值**）
  → Native IPC / `jcr-mmr-002_lerobot_bridge` → `JCR-MMR-002EventStreamRecorder`（持续 pump、
  `events.jsonl` + fsync、原子 `stream_state.json` + 远端 ACK、finish 出 v1 manifest、
  `convert_jcr-mmr-002_episode` → LeRobot Dataset）。
- 关键语义：JCR-MMR-002 是唯一真值，LeRobot 不重实现运动安全；Dataset-ON/OFF 共用同一 canonical
  事件语义（OFF 不写 Episode 目录/manifest）；事件读取与 ACK 绑定 **Episode 身份 +
  消费者 token**；**未 ACK 的上一 Episode 阻止新 Episode**；**缓冲满 fail-closed**。
- S0：首版安装审计 PASS（249 文件），安装树无 sim 资源；运行时
  `runtime.mode=hardware` + `hardware.enabled=false`（装得上但默认不动）。
- 自认缺口：部分 VLA/timing/teleop/chassis 事件是 **no-op**；**producer 无持久 spool**。
- `baseline/` 只存哈希与文档副本、不存本体（与生态"仓外资产 + 哈希清单"一致）。

## 与 JCHENG 的关系

对比与吸收建议见报告
[20261203-ercs-jcr-mmr-002-event-stream.md](../../reports/20261203-ercs-jcr-mmr-002-event-stream.md)。
结论：吸收 4 条设计决策（Episode 身份 + token、未 ACK 阻新集、OFF 共享语义、缓冲满
fail-closed），**不吸收代码**；producer spool 单独立项。

## 已执行 vs 推断

- **已执行**：只读文件读取、两个工作仓库 `git bundle create` + 归档、SHA-256 快照。
- **未执行**：任何构建、运行、硬件访问；S3–S6 正文阅读。
