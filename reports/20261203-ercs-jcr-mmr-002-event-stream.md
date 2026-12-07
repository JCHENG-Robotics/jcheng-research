# ERCS / JCR-MMR-002 事件流：哪些设计值得吸收进 JCHENG

> Report status: **draft**. Date: 2026-12-03.
> Author: ZCode, for J. Cheng. Reviewer: pending.
> Decision this informs: 是否为 JCHENG 引入「Episode 身份 + 消费端 ACK + fail-closed 缓冲」的录制语义，以及是否要一份 producer 侧持久 spool。
> Research boundary: 只读审计 3090 上的 ERCS 工作树（`ums-xu:~/ERCS`，含 25 G 工作区与 18 G checkpoint），未构建、未运行、未接触 JCR-MMR-002 硬件；JCHENG 侧只读 `jcheng-system@a49972c` 与 `jcheng-learning@cf03b7f`。无 JCR-MMR-002 实机访问。

## 01. Executive Summary

**建议吸收 4 条设计决策，不吸收任何代码。**

1. **Episode 身份绑定消费端 token + 上一集未 ACK 阻断新集**（A 级，文档明确）——
   这是"录制是特权"而不是"录制是旁路"，我们的 `jcheng.dataset.v1` 目前没有这一层。
2. **Dataset-ON/OFF 共享同一套 canonical 事件语义**（A）——开关录制不改变真值来源；
   我们的 native writer 只有"写/不写"，没有"同语义的可选录制"。
3. **缓冲满 fail-closed**（A）——丢事件比停录更不可接受，这条与我们 `truth` 的
   fail-closed 精神一致，可直接借。
4. **契约三元组各自编号**（Native contract 7 / wire 31 / ROS2 contract 9，A）——
   给我们"接口契约 + lock + tag"一个外部先例。

主要风险：ERCS 自己承认 **producer 无持久 spool**、部分 VLA/timing/teleop/chassis
事件是 no-op（A），且全部结论只到"软件/仿真通过、实机未验证"（A）。所以它能给我们
**语义**，不能给我们**证据**。

## 02. Research Questions

- ERCS 把"控制真值 → 数据录制"这条链拆成了哪几层，边界落在哪？
- 其中哪些决策与 JCHENG 的 lease / `ExecuteMotion` / telemetry 分层冲突，哪些互补？
- 若吸收，最小可行实验是什么，失败判据是什么？
- 明确不做：不评估 JCR-MMR-002 控制算法，不评价 R3.6.6 交付包质量，不引入厂商代码。

## 03. Current System Analysis（JCHENG 现状，A 级）

- `jcheng-system@a49972c`：`jcheng-system` 持有 lease、deadman、限位、stop latch；
  `ExecuteMotion` 是唯一运动入口；`docs/STATE-RELAY.md` 明确 relay **不改标签**
  （`commanded`/`timed` 原样转发），消费端自己按 `measured` 判断，非 measured 即
  fail-closed。
- `jcheng-learning@cf03b7f`：`src/jcheng_learning/native/writer.py` 写
  `jcheng.dataset.v1` / `jcheng.episode.v1` / `jcheng.provenance.v1`，同步单线程、
  deterministic，`TRUTHS = {measured, commanded, unknown}`，`root_hash` +
  `write_sha256sums`；`reader.py` 校验帧数与 manifest 一致。
- **缺口**：整个生态里没有任何"录制会话"概念——没有 Episode 身份、没有消费端 ACK、
  没有并发消费者互斥、没有崩溃恢复语义；数据集要么离线导入，要么脚本同步写。

## 04. Research Methodology

- 读取 3090 `~/ERCS/README.md` 全文 + `docs/current/` 全部 23 篇文件名与其中
  `S1_EVENT_STREAM.md`、`S2_EVENT_INGEST.md`、`EPISODE_HANDOFF.md`、
  `MEDIA_CONTRACT.md` 的正文；读取 `contracts/{crosslayer,nrp}` 目录结构。
- 对两个工作仓库只取 git 头：`jcr-mmr-002-control-r366-sdk` = `c27889d`
  (`n1-bridge-hardening`)、`lerobot-jcr-mmr-002` = `b18a2cf` (`n4-pi05-checkpoint`)，
  打成 bundle 归档（63 M / 139 M），**未导入任何仓库**。
- 排除：`checkpoint/`（18 G，权重）、`jcr-mmr-002-control/`、`tjyx-jcr-mmr-002-control/`（只读
  交付基线，2.3 G×2，私有源 `git.intretech.com`）。
- 不做动态验证：无 JCR-MMR-002 实机、无可运行环境。

## 05. Literature Review

不适用（本对象是内部工程工作树，不是论文）。相关的外部依据仅限 LeRobot Dataset v3
格式，已在 `references/datasets-benchmarks/lerobot-v3-data-integrity.md` 记录。

## 06. Repository Investigation（A 级，静态）

### 6.1 链路

```text
LeRobot / Teleop / VLA
        |
        v
JCR-MMR-002 control service —— Lease / Safety / action admission / execution / Episode truth
  ├─ Dataset-ON : DatasetSessionRecorder -> events.jsonl + manifest + event journal
  └─ Dataset-OFF: journal_only_recording_port -> canonical event journal only
        |
        v  Native IPC / jcr-mmr-002_lerobot_bridge
LeRobot JCR-MMR-002EventStreamRecorder
  ├─ 录制期间持续 read/pump
  ├─ append events.jsonl -> fsync
  ├─ atomic stream_state.json -> remote ACK -> atomic confirmed state
  └─ finish -> v1 manifest -> convert_jcr-mmr-002_episode -> LeRobot Dataset
```

### 6.2 边界声明（原文要点）

- JCR-MMR-002 是控制、安全、Lease、动作准入、执行反馈与 canonical Episode 的**唯一真值**；
  LeRobot **不**重新实现 JCR-MMR-002 运动安全。
- Dataset-ON/OFF **共用同一 canonical 事件语义**；OFF 不写 Episode 目录/manifest。
- 事件读取/ACK 绑定 **Episode 身份 + 消费者 token**；**未 ACK 的上一 Episode 阻止
  新 Episode**；**缓冲满 fail-closed**。
- 仿真只用于开发；首版实机安装包不含仿真资源，运行时 `runtime.mode=hardware` 且
  `hardware.enabled=false`（即"装得上但默认不动"，fail-closed）。

### 6.3 工作包状态（原文 S0–S6 表）

| 包 | 状态 | 已验证 | 未完成 |
|---|---|---|---|
| S0 首版/仿真隔离 | 完成 | 249 文件安装审计 PASS；安装树无 sim 资源 | 目标机安装未验证 |
| S1 canonical 事件出口 | 基本完成（软件/仿真） | journal 默认关闭；token/Episode；背压/fault；Dataset-OFF；序号/采样重置；start 失败回滚；长 Episode、多 Episode、SIGKILL 恢复 | 部分 VLA/timing/teleop/chassis 事件 no-op；**producer 无持久 spool**；真实设备 |
| S2 事件摄取 | 软件/仿真 | 见 `S2_EVENT_INGEST.md` | 实机 / 相机 / 跨机 |

契约编号：Native API `3.5.0`、native contract `7`、wire `31`、ROS2 contract `9`。
入口文件自述状态：**JCR-MMR-002 R3.6.6 仍为 `PREQUAL / TARGET_REQUIRED`**——软件与仿真通过
不等于实机资格。

## 07. Comparative Analysis

| 问题 | JCHENG | ERCS | 关系 |
|---|---|---|---|
| 运动/安全真值唯一持有者 | `jcheng-system`（lease、deadman、限位、stop latch） | JCR-MMR-002 control service | **同构** |
| 数据侧是否重实现安全 | 不（learning 只提案 intent） | 不（LeRobot 不重实现 JCR-MMR-002 安全） | **同构** |
| Episode 身份 | 无 | `(episode_id, consumer_token)` | **ERCS 领先** |
| 消费端确认 | 无 | ACK + 原子 `stream_state.json` | **ERCS 领先** |
| 并发录制互斥 | 无 | 未 ACK 阻新 Episode | **ERCS 领先** |
| 丢失事件处理 | 同步写、写失败即抛 | 缓冲满 fail-closed | **ERCS 领先（流式前提下）** |
| 关闭录制的语义 | "不写" | OFF 仍产 canonical journal | **ERCS 更严格** |
| 真值标签 | `{measured, commanded, unknown}`，relay 不重标 | 事件类别 + Episode 真值 | 互补 |
| 崩溃恢复 | 无（离线导入） | SIGKILL 恢复已验（仿真） | **ERCS 领先** |
| producer 持久化 | 同步写不需要 | **无 spool（自认缺口）** | 两者都怕同一件事 |
| 契约治理 | interfaces + lock + tag + CI clone | 三编号（native/wire/ROS2）+ 只读基线 + baseline 哈希 | 互证 |

## 08. Critical Findings

1. **ERCS 的强项是编号与边界，不是结果。** 它所有"已验证"都止步于软件/仿真；实机、
   相机、跨机三类全部未验（A）。拿它当"JCR-MMR-002 实机可用"的证据会越界。
2. **producer 无持久 spool 是它自己写下的缺口（A）**，而"JCR-MMR-002 是唯一真值"恰恰意味着
   producer 崩溃时只有它知道丢了什么。我们的同步 writer 不依赖这个，但一旦改成流式，
   同一个坑会原样出现。
3. **部分事件是 no-op（VLA/timing/teleop/chassis，A）**：事件流"跑通"不等于"信息完整"，
   这与我们 `completeness` 那类断言的教训一致——**通道存在 ≠ 字段有值**。
4. `PREQUAL / TARGET_REQUIRED` 与"安装树无 sim 资源"的做法，和我们 A15/A16 的
   fail-closed 证据风格独立收敛到同一结论（C，推断）。
5. 反例：ERCS 用 18 G checkpoint 与 2.3 G×2 只读交付包支撑工作区，重；我们的生态
   倾向"仓外资产 + 哈希清单"，ERCS 的 `baseline/` 只存哈希不存本体，这一点值得抄。

## 09. Engineering Applicability

| 决策 | 改动面 | 收益 | 风险 |
|---|---|---|---|
| Episode 身份 + consumer token | `native/writer.py` 增加 `session_token` 与 `episode.parent`；reader 校验 | 阻止两个消费者写同一 episode；可审计 | 现有数据集 schema 需 minor bump + 兼容读 |
| 未 ACK 阻新集 | 录制会话状态机（新增） | 防丢集、防覆盖 | 现场若 3 台消费者，需明确定义"谁 ACK" |
| 缓冲满 fail-closed | 仅流式路径 | 丢事件优于静默丢 | 录制会被打断，需运维手册 |
| OFF 共享语义 | provenance 增加 `recording: on/off` | 数据来源一致可解释 | 现有 manifest schema 影响 |
| producer 持久 spool | 新组件 | 崩溃可补 | 复杂度最高，**建议单独评估，不进第一批** |

## 10. Recommended Approach

**吸收 1–4，不做 5。**

- 第一批：Episode 身份 + token、未 ACK 阻新集、OFF 语义、缓冲满 fail-closed——全部落在
  `jcheng-learning` 的 native 存储与会话语义，不碰 `jcheng-system` 权限面。
- **不推荐**：引入 JCR-MMR-002 控制代码/限位/ROS2 contract 9；把 ERCS 的实机结论当证据；
  引入其 18 G checkpoint 工作方式。
- 明确拒绝的方案：把 ERCS 整体 vendor 进 `jcheng-system` —— 两套 lease 语义并存必然分叉。

## 11. Experimental Design（**未运行**）

- 假设：加入 token + ACK + 阻塞语义后，单机双消费者与 SIGKILL 场景不再产生"两个集
  都自称完整"的数据集。
- 基线：现行 `native/writer.py` 同步写（无会话概念）。
- 变量：消费者数（1/2）、崩溃点（写前/写中/写后）、录制开关（ON/OFF）。
- 指标：完整集数、manifest 与帧数一致性、`root_hash` 可复算率、恢复后重复帧数。
- 验收：双消费者下 0 个自称完整的冲突集；SIGKILL 后恢复要么补全要么明确 fail-closed。
- 失败判据：出现"两个集都通过 `reader` 校验且内容重叠"。
- 回滚：开关默认关闭，旧 schema 读路径不变。

## 12. Limitations & Uncertainties

- 未在 JCR-MMR-002 实机验证任何 ERCS 结论；未读 S3–S6 正文（只读文件名与 S0–S2 状态）。
- 未读 `contracts/crosslayer`、`contracts/nrp` 的具体条目，无法判断其与 interfaces 的
  字段级冲突。
- 18 G checkpoint 与两个 bundle 只归档未展开，故 S2 之后的行为细节未核。
- 要关闭这些缺口需要：JCR-MMR-002 实机访问、`docs/current/` 剩余 19 篇正文、两个 bundle 的
  实际导入与 diff。

## 13. References

- ERCS 工作树：`ums-xu@192.168.5.3:~/ERCS`（`README.md`、`docs/current/*`、
  `contracts/*`、`decoupling/*`、`baseline/*`），快照
  `3P1_renew/phase1-piperx-absorb/3090/ERCS/`，SHA-256 见同目录
  `manifest/3090.sha256`。来源记录：[ercs-jcr-mmr-002-event-stream.md](../references/system/ercs-jcr-mmr-002-event-stream.md)。
- 代码 bundle（未导入）：`jcr-mmr-002-control-r366-sdk@c27889d`（`n1-bridge-hardening`）、
  `lerobot-jcr-mmr-002@b18a2cf`（`n4-pi05-checkpoint`）。
- JCHENG：`jcheng-system@a49972c`（`docs/STATE-RELAY.md`、`docs/SAFETY.md`）、
  `jcheng-learning@cf03b7f`（`src/jcheng_learning/native/writer.py`、`reader.py`）。
