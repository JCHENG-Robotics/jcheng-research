# 20261207 — PixelCodePolicy 留持观察 MVE

- **状态**：**Inconclusive（数据门禁未通过）**；原版设计已恢复；标签验收入口与首批
  10+10 计划已冻结；**B 的真实回放未启动**。
- **决定**：**补数据**（采集 + 独立标注首批 10 正 + 10 负）。B 继续作为唯一离线
  基线；C 不生成、不评审。
- **范围**：只读数据审计、离线回放检查、来源恢复、标签验收入口、采集/复核计划。
  无整仓集成、无运行时接入、无实机采集/运动。
- **原版设计**：[design.md](design.md)（Owner 附件恢复，canonical）
- **对齐记录**：[design_alignment.md](design_alignment.md)
- **接口证据**：[interface_evidence.md](interface_evidence.md) · [logs/upstream-synthetic-smoke.jsonl](logs/upstream-synthetic-smoke.jsonl)
- **数据审计**：[data_audit.md](data_audit.md) · [data/audit.json](data/audit.json)（保持 `d8b8b53`，未改写）
- **标签验收**：[data/label_manifest.v2.schema.json](data/label_manifest.v2.schema.json) · [scripts/validate_labels.py](scripts/validate_labels.py) · [data/acceptance_policy.v1.json](data/acceptance_policy.v1.json)
- **首批计划**：[batch1_checklist.md](batch1_checklist.md) · [data/batch1_plan.v2.json](data/batch1_plan.v2.json)
- **v1 快照**：[data/label_manifest.schema.json](data/label_manifest.schema.json) · [data/batch1_plan.json](data/batch1_plan.json) · [scripts/validate_labels_v1.py](scripts/validate_labels_v1.py)
- **标注要求**：[labeling.md](labeling.md)

> `result.md` **未创建**：真实配对回放没有执行，不用合成或未标注结果填充。

---

## 1. 一句话结论

现有 PiPER 材料能证明“帧、实测状态、时间对齐可读且可复现”，但**不能证明任何一个
试次的物体仍在手**：57 次录制抓取中 0 次有独立留持标签；56 次 PiPER 试次（52 次
连续帧 + 4 次静态图）全部 `unresolvable`。因此 A/B/C 配对回放无法开始，C 的优劣
没有证据，B 也没有在真实留持样本上被测过。

**最重要的失败案例**：2026-12-06 `full_run12` —— 闭合行程 55.7 mm 落在 A 的接受带
（54.0–59.5），抬起 `COMPLETED`，但侧视校正 dx 从 −15.88 → −12.51 → −14.80 mm，
d040 时 −21.29 mm，始终未落座；`place_result.json` 仍写 `insert_ok: true`。这同时
说明：闭合行程不是留持，软件 `COMPLETED`/`insert_ok` 也不是物理结果。

## 1.1 本轮验收修复（v2）

原版设计、原始审计和 v1 计划快照均保留；v2 只改验收入口：

1. **门槛范围**：可行性只计 `dev/val`；确认只计 `holdout`。全 holdout 的 10+10
   在可行性下计 0 正 0 负，不能通过；dev/val 的 30+60 不能通过确认。
2. **物理试次去重**：同一 `video_sha256` 且观察窗口 `[close−0.5, decision]` 重叠的
   行只计一次；长录像的非重叠切片允许各自计数。重复 `trial_id` 全部拒绝。
3. **相机—总线同步**：每会话 ≥30 个**不同原始相机帧**（同一 `camera_ns` 重复行只计
   一次；不同相机帧可配同一总线样本），统计 `median/p95/max`；**p95 ≤33.3 ms**
   （30 fps 一帧）、**max ≤50.0 ms**（约 20 Hz 总线一个采样）。未测、样本不足或
   超差在进入分母前剔除；**10 s 同步差判不合格**。导入文件的逐行差值单独记录。
4. **主指标固定在 `lift + 1.0 s`**：此刻是否仍夹持同一物体。之后的滑移写入
   `post_decision_slip_s`，落座写 `place_outcome`，两者都不改变主标签。闭合后未离台
   的试次按可观察物理状态标注：仍夹住 → `held` 观测样本（对主指标 `unresolvable`，
   不是负例）；空夹 → `lost-or-empty/empty_close`。`full_run12` 无独立标签，继续
   只作落座误报案例。

## 2. 来源恢复（本轮）

Owner 附件 `20261207-pixel-code-policy-research.zip` 补齐了上一轮缺失的材料。已恢复
并入库，原审计记录保持 `d8b8b53` 不变：

| 文件 | sha256 | 状态 |
|---|---|---|
| [design.md](design.md)（原版） | `164c45f5…` | **canonical**；逐项对齐见 [design_alignment.md](design_alignment.md) |
| [logs/upstream-synthetic-smoke.jsonl](logs/upstream-synthetic-smoke.jsonl) | `d3891efd…` | 上游三包冒烟日志；接口证据，见 [interface_evidence.md](interface_evidence.md) |
| [reports/20261207-pixel-code-policy.md](../../reports/20261207-pixel-code-policy.md) | `c65af592…` | 调研报告草稿（评审待定） |
| [references/manipulation/pixel-code-policy.md](../../references/manipulation/pixel-code-policy.md) | `8e8e0fc1…` | 来源登记（访问日 2026-12-07） |
| [design_reconstructed-20261207.md](design_reconstructed-20261207.md) | — | 重建版，标 **superseded**，仅保留用于审计 |

上一轮 README 的“附件缺口”已关闭：报告、来源登记、原版设计与冒烟日志均可从仓库
内链接。重建版不再是门禁依据。

## 3. 原版门禁（以原版为准）

重建版遗漏或弱化了以下条款，均已按原版恢复：

1. **5 Hz 延迟**：当候选处理目标为 5 Hz 时，端到端软件 **p95 ≤100 ms、p99 ≤200 ms**；
   采集时效用观测链本地预算，不并入软件处理门槛。重建版只写了“记录 p95/p99”，
   没有数值门槛。
2. **负例误确认**：C 对负试次**零误确认**、正例确认率 ≥**90%**，并且确认率较 B
   高 ≥**10 个百分点**，或首次可靠判断中位时间快 ≥**100 ms** 且正例确认率下降
   ≤**5 个百分点**。
3. **注入拒绝**：所有注入的陈旧、失配、不可见窗口不得确认 `HELD`；拒绝分支不得
   放行。
4. **零误确认区间**：60 个独立负例、零误确认 → 单侧 95% 二项上界约 **4.9%**；
   试次相关性会减弱结论，按 session 分层报告。
5. **停止/回退**：任一负例误确认、拒绝分支放行、越权或超时淘汰 → 停止、保留失败
   片段、回退 B；C 与 B 无区别则优先维护 B。

逐项差异（含标签来源、C 禁止额外相机/标签、p50/覆盖率/配对区间等）见
[design_alignment.md](design_alignment.md)。

## 4. 代码核对（按当前 `origin/main`）

| 仓库 | 版本 | 与实验相关的实现 | 核对结果 |
|---|---|---|---|
| `jcheng-perception` | `7a496cf`（retention 合并于 `36c2917`） | `jcheng_perception_core/retention.py::observe`；`scripts/inhand_retention.py`（ArUco 采集辅助） | 六态分类器存在；`gripper_closed` 永不作为 `HELD`；缺失检测是 `None`/occluded，不是 `False`；28 项专项测试复跑通过 |
| `jcheng-learning` | `b1fe0b5` | `src/jcheng_learning/replay/offline_replay.py`（`replay_observation` / `replay_all`） | 只读观察回放；`motion_authority=none`、`hardware_access=false`；51/51 集已有 DTC 回放证据；本会话复跑 ep_0000 成功 |
| `jcheng-skills` | `93bfea6`（`origin/main`） | `verification.verify_retention` v0.2.0 | 消费 `retention.observe` 六态；`retained` 的 `physical` 仍是 `simulated`；12 条 replay 记录中 **0 条**是 retention |
| `jcheng-benchmark` | `8c7e638`（`origin/main`） | 无 retention suite；最近的是 `skill-replay-agreement-v1` 与 `-by-trial-v1` | 没有可复用的留持基准入口；技能回放一致率不等于物理留持 |
| `jcheng-research` | `7835e17`（分支基点） | 本实验目录 | — |

关键限制（来自 perception 自己的文档）：`docs/RETENTION_OBSERVABILITY.md` 明确写
“没有带标签的 PiPER 在手序列，也没有真实滑移样本”；顶部相机只有对**带 tag 的
物体**才可能给出在手位姿。现有 51 集演示没有 tag、没有物体 id、没有在手窗口标注。

## 5. 数据门槛结果（保持 `d8b8b53`）

| 项 | 结果 |
|---|---|
| 录制组 | 6 组（PiPER 4 组 + AR5 1 组 + 纯关节 1 组） |
| PiPER 录制抓取 | 57（RG-1 51 + RG-2 2 + RG-3 4） |
| 可回放（连续帧 + 实测状态） | 52（RG-1 51 + RG-2 1；RG-2 ep1 被 `studio_edits` 排除） |
| 仅静态图/日志 | 4（RG-3） |
| 独立标注正例 | **0**（1 个静态图候选） |
| 独立标注负例 | **0**（2 个文档候选） |
| `lost-or-empty` | **0**（51 集夹爪平台均 ≥ 35.0 mm，无空夹候选） |
| `unresolvable` | **56**（52 集 own-real + 4 次 system 抓取） |
| 已有观察回放 | 51/51 集（DTC 2026-12-06）；本会话 1 集 |
| 留持回放 | **0** |

门槛要求至少 10 正 + 10 负（确认试验 30 正 + 60 负）。**未通过。**

## 6. 标签验收入口（v2）

按 [labeling.md](labeling.md) 读取独立标签清单，校验试次 ID、物体 ID、会话、视频
哈希、标定版本、主判定窗口和时间同步统计；标签清单留在授权位置，仓库只收聚合报告。
清单 schema 为 [v2](data/label_manifest.v2.schema.json)；v1 schema/自检保留为快照。

```bash
python3 -I scripts/validate_labels.py \
  --manifest "$LABEL_MANIFEST" --root "$DATA_ROOT" --check-files \
  --gate feasibility --out data/label_acceptance.v2.json
```

**分桶**：

| 桶 | 含义 |
|---|---|
| `qualified` | 结构、物体/会话、视频哈希、标定、`decision_s`、同步统计全部通过，标签为 `held / slipped / lost-or-empty` |
| `unresolvable` | `unresolvable` 标签、同步缺失/超差/样本 <30、窗口不足、无 lift 的 held 观测、未处理拒绝 |
| `missing_label` | `label=null`、非独立来源、缺标注者/置信度/证据 |
| `rejected` | 重复 `trial_id`、重复物理试次（同视频哈希 + 重叠窗口）、缺 ID/物体/会话、坏哈希、标定不匹配、窗口自相矛盾 |

**时间对齐分两笔记**：

- `imported_frame_state_skew_ms`：导入文件内部的逐行差值（51 集为 0.0 ms），只是
  文件属性；
- `camera_bus_sync`：每会话 ≥30 个**不同原始相机帧**（同一 `camera_ns` 重复只计一次；
  不同帧可共享一个总线样本），报 `samples`、`median_abs_ms`、`p95_abs_ms`、
  `max_abs_ms`。验收 **p95 ≤33.3 ms、max ≤50.0 ms**
  （当前 30 fps / 约 20 Hz 链）；未测、样本不足或超差记 `unresolvable`，在进入
  分母前剔除。10 s 同步差明确不合格。见
  [data/acceptance_policy.v1.json](data/acceptance_policy.v1.json)。

**主指标**：`decision_s = lift_s + 1.0`；此刻是否仍夹持同一物体。decision 之后的
滑移记 `post_decision_slip_s`，落座记 `place_outcome`，都不改变主标签。无 lift 的
空夹用 `decision_s = close_s + 1.0`，可计 `lost-or-empty/empty_close`；无 lift 但仍
夹住的 `held` 是观测样本，对主指标 `unresolvable`，不是负例。

**离线自检**（合成用例，[logs/label_validation_selftest.v2.log](logs/label_validation_selftest.v2.log)）：

```text
counts={'trials': 21, 'qualified': 8, 'unresolvable': 4, 'missing_label': 1, 'rejected': 8}
```

覆盖：全 holdout 10+10 可行性失败；dev/val 10+10 通过；dev/val 30+60 确认失败；
holdout 30+60 通过；同视频同窗口不同 ID 只保留一行；同视频非重叠窗口两行都保留；
同步 10 s 超差被剔除；样本 <30 被剔除；有效同步计入；decision 前滑移的 held 被拒；
decision 后滑移单独记录；无 lift 的 held 为不可判定；无 lift 空夹计负例；重复
`trial_id` 全部拒绝；标定/窗口/哈希错误拒绝。机器可读：
[data/label_acceptance.selftest.v2.json](data/label_acceptance.selftest.v2.json)。
v1 自检 [data/label_acceptance.selftest.json](data/label_acceptance.selftest.json)
保留为快照。

## 7. 首批 10 正 + 10 负（v2 已冻结）

[data/batch1_plan.v2.json](data/batch1_plan.v2.json) 与
[batch1_checklist.md](batch1_checklist.md) 固定了 20 个槽位；checker 通过
（[logs/batch1_plan_check.v2.log](logs/batch1_plan_check.v2.log)）：

| 项 | 值 |
|---|---|
| 正例 / 负例 | 10 / 10 |
| 负例分层 | 滑移 4、空夹/空抓 6；**没有 `not_lifted` 负例** |
| 观测样本 | 2 个“闭合后未离台”，不计入 10+10，也不默认算负例 |
| 会话 | 2（`S-dev-01` dev、`S-val-01` val）；**不用最终留出集** |
| 物体 | 托盘 `tray-128x86`、盒子 `box-86x128` 各 10 槽位 |
| 复核 | 4/20（20%）由 `L2` 第二复核 |
| 拒绝分支 | 5 个样本（遮挡/陈旧/乱序/错目标/丢帧各 1），不计入 10+10 |
| 主判定 | `decision_s = lift_s + 1.0`；之后的滑移/落座分别记录 |
| 同步门禁 | ≥30 个不同相机帧，p95 ≤33.3 ms，max ≤50.0 ms |
| 落座 | `place_outcome` 另记；`held + not_seated` 仍是正例，不是负例 |

v1 计划 [data/batch1_plan.json](data/batch1_plan.json) 保留为快照；v2 仅把 N09/N10
从 `not_lifted` 负例改为 `empty_close`，并加入观测样本与时间/重复规则。

**当前授权仅限离线准备**；计划不授权采集、DDS、设备或运动。

## 7.1 P01 首个真实正例（离线准备完成，授权未到位）

**P01 尚未采集、未标注、未验收，未计入首批。** 会话授权不在本轮输入中，因此没有
开启相机/DDS/设备，也没有生成任何真实 P01 数据。

离线包已就绪：

- [p01_runbook.md](p01_runbook.md)：授权 → 录像 → 标定 → 同步 → 双标注 → 单条验收；
- [scripts/sync_stats.py](scripts/sync_stats.py)：≥30 个不同相机帧的同步统计，
  同一帧重复只计一次、不同帧可共享总线样本；
  p95 ≤33.3 ms、max ≤50.0 ms；10 s 偏移判失败；
- [data/p01_manifest.template.json](data/p01_manifest.template.json)：v2 单条 manifest 模板；
- [data/p01_label_sheet.csv](data/p01_label_sheet.csv)：L1/L2 两位标注者的空白记录表。

单条验收命令（获授权后使用，省略 `--gate`）：

```bash
python3 -I scripts/validate_labels.py \
  --manifest "<authorized-root>/S-dev-01/p01_manifest.json" \
  --root "<authorized-root>/S-dev-01" \
  --check-files --details \
  --out "<authorized-root>/S-dev-01/p01_acceptance.json"
```

**命令路径已用合成数据 dry-run 验证**（[logs/p01_command_dryrun_synthetic.log](logs/p01_command_dryrun_synthetic.log)，
`dataset_id=SYNTHETIC-P01-DRYRUN-NOT-EVIDENCE`）：`qualified=1`、`fatal=[]`、
`gate=None`、同步 p95/max 5/10 ms。**这不是 P01 结果，不是证据。**

**待补项**：

1. P01 的 per-session 授权（日期、操作者、范围、存储位置）。
2. 连续录像（`close−0.5 s` 到 `decision+2 s`）、原始文件与 `sha256`。
3. 会话标定包（相机/cell/TCP/夹爪）与 `calibration_id`/`hash`。
4. ≥30 个**不同相机帧**的 `camera_bus_sync` 样本（重复帧只计一次，不同帧可共享
   总线样本），p95 ≤33.3 ms、max ≤50.0 ms。
5. `L1` 与 `L2` 两位独立标注（`decision=lift+1.0`；后段滑移/落座单列）。
6. 填好 manifest 后单条验收；`qualified=1` 且 `fatal=[]` 才计入首批第 1 个正例。

P01 合格后直接计入冻结首批计划；失败则记录具体缺项，先修复再继续收样，不降低门槛。

## 8. 实际运行与可复跑命令

环境：Python 3.12.3、OpenCV 4.6.0（ArUco 可用）、pytest 7.4.4、16 vCPU；无 GPU
参与。路径用环境变量，不在仓库记录本机绝对路径。

```bash
export JCHENG_ROOT=${JCHENG_ROOT:-$HOME/01_Projects/jcheng-robotics}
export DATASET=${DATASET:-$HOME/datasets/jcheng-native/own-real-piper_x-20261129-000004}
export QUALITY=${QUALITY:-$HOME/datasets/own-real-piper_x-20261129-000004.quality.json}
```

### 8.1 数据审计（保持原结果）

```bash
cd "$JCHENG_ROOT/jcheng-research/experiments/20261207-pixel-code-policy"
python3 -I scripts/audit_data.py \
  --dataset "$DATASET" --quality "$QUALITY" \
  --evidence "$JCHENG_ROOT/jcheng-system/deploy/piper-cell/evidence" \
  --evidence "$JCHENG_ROOT/servo_session" \
  --redact-prefix "<workspace>=$JCHENG_ROOT" \
  --redact-prefix "<home>=$HOME" \
  --out data/audit.json
```

输出摘要（本轮回放）：

```text
episodes=51 frames=25541 labelled=0 outcomes={'unknown': 51} close=51 lift_proxy=51
empty_close=0 counts_agree=True monotonic=True skew_ms_max=0.0 camera_cal=False
grasp_plateau_mm min/median/max [35.0, 37.8, 42.6]; close_travel_mm [21.0, 35.8, 53.9]
```

### 8.2 标签验收入口与首批计划（v2）

```bash
python3 -I scripts/validate_labels.py --self-test \
  --out data/label_acceptance.selftest.v2.json
python3 -I scripts/check_batch_plan.py --plan data/batch1_plan.v2.json \
  --out data/batch1_plan_check.v2.json
```

验收：

```bash
python3 -I scripts/validate_labels.py \
  --manifest "$LABEL_MANIFEST" --root "$DATA_ROOT" --check-files \
  --gate feasibility --out data/label_acceptance.v2.json
```

### 8.3 合成回归（现有实现，不改代码）

```bash
# perception / learning / skills / benchmark: origin/main 的只读 worktree
git -C "$JCHENG_ROOT/jcheng-perception" worktree add --detach \
  "$JCHENG_ROOT/.worktrees/pcp-perception-20261207" origin/main
cd "$JCHENG_ROOT/.worktrees/pcp-perception-20261207"
python3 -m pytest -q tests/test_retention_observer.py tests/test_inhand_retention.py

git -C "$JCHENG_ROOT/jcheng-learning" worktree add --detach \
  "$JCHENG_ROOT/.worktrees/pcp-learning-20261207" origin/main
cd "$JCHENG_ROOT/.worktrees/pcp-learning-20261207"
python3 -m pytest -q tests/test_replay_offline.py
JCHENG_OCU_REAL_DATASET="$DATASET" python3 -m pytest -q tests/test_replay_offline.py

git -C "$JCHENG_ROOT/jcheng-skills" worktree add --detach \
  "$JCHENG_ROOT/.worktrees/pcp-skills-20261207" origin/main
cd "$JCHENG_ROOT/.worktrees/pcp-skills-20261207" && python3 -m pytest -q tests

git -C "$JCHENG_ROOT/jcheng-benchmark" worktree add --detach \
  "$JCHENG_ROOT/.worktrees/pcp-benchmark-20261207" origin/main
cd "$JCHENG_ROOT/.worktrees/pcp-benchmark-20261207" && bash scripts/check_repo_gate.sh
```

本轮结果：

| 检查 | 结果 | 日志 |
|---|---|---|
| perception retention（21 feature + 7 synthetic ArUco） | **28 passed** | [logs/perception_retention_tests.log](logs/perception_retention_tests.log) |
| learning replay（合成） | **4 passed, 1 skipped** | [logs/learning_replay_tests.log](logs/learning_replay_tests.log) |
| learning replay（真实 ep_0000） | 511 帧，digest `sha256:52d33095…` | [logs/learning_replay_ep0000.log](logs/learning_replay_ep0000.log) |
| skills 全套（`origin/main`） | **266 passed** | [logs/skills_tests.log](logs/skills_tests.log) |
| benchmark gate（`origin/main`） | **gate OK** | [logs/benchmark_gate.log](logs/benchmark_gate.log) |
| 标签校验自检 v2 | **self-test OK**，21 行 / 8 qualified / 4 unresolvable / 1 missing / 8 rejected | [logs/label_validation_selftest.v2.log](logs/label_validation_selftest.v2.log) |
| 首批计划检查 v2 | **passed=True**，10+10 / 4 滑移 + 6 空夹 / 2 观测样本 / 2 会话 / 4 复核 | [logs/batch1_plan_check.v2.log](logs/batch1_plan_check.v2.log) |
| v2 回归（validator + plan self-test） | 7 个计划用例 + 15 个标签用例全部通过 | [logs/acceptance_regression.v2.log](logs/acceptance_regression.v2.log) |
| camera-bus sync 自检 | 6 个用例：30 个不同帧通过、同一对重复 30 次判样本不足、30 帧共享一个总线样本通过、10 s 偏移拒绝、29 帧拒绝、60 ms 拒绝 | [logs/sync_stats_selftest.log](logs/sync_stats_selftest.log) |
| P01 单条命令 dry-run（合成） | `qualified=1`、`fatal=[]`、`gate=None`、p95/max 5/10 ms；**非证据** | [logs/p01_command_dryrun_synthetic.log](logs/p01_command_dryrun_synthetic.log) |
| research gate | **gate OK** | [logs/research_gate.log](logs/research_gate.log) |

## 9. 本轮未执行

| 项 | 原因 |
|---|---|
| A 诊断评分 | 没有标签；A 只能逐物体重建区间 |
| B 留持回放 | 10+10 合格标签尚未产生；观测源未独立验证 |
| C 生成 | 依赖开发示教/标签；数据门禁未过 |
| `result.md` | 真实回放未执行 |
| 整仓集成 / 运行时 / 实机采集 | 超出本轮范围，需另行评审与授权 |

## 10. 何时可以启动 B 的真实回放

以下全部满足后，才在冻结的可行性集上跑 B（仍为离线，不接运行时）：

1. 10 正 + 10 负全部 `qualified`，覆盖 dev/val ≥2 个录制会话；
2. 每个试次的视频哈希、标定版本、`decision_s` 窗口通过
   `validate_labels.py --check-files`；
3. `camera_bus_sync` 按 ≥30 个不同相机帧统计（重复帧只计一次），p95 ≤33.3 ms、
   max ≤50.0 ms；导入文件逐行差值单独记录；
4. 同一物理试次无重复计数；长录像切片窗口互不重叠；
5. 遮挡/陈旧/乱序/错目标/丢帧的拒绝分支已单独验证；
6. 标签清单与哈希已冻结，标签未泄漏给 B/C；
7. 单独的评分授权与运行记录已就绪。

B 的可行性回放之后，才允许在开发示教上生成一版 C；C 仍只能使用与 B 相同的输入。
C 的门槛是原版的零误确认、≥90% 正例确认，以及 +10 个百分点或 −100 ms（≤5 个
百分点退化）二者之一；5 Hz 时 p95 ≤100 ms、p99 ≤200 ms。

## 11. 下一步

1. 按 [batch1_checklist.md](batch1_checklist.md) 采集首批 20 个槽位（需单独授权）。
2. 用 `validate_labels.py` 验收；先达到 10 正 + 10 负 `qualified`，再冻结清单与哈希。
3. 启动 B 的离线可行性回放；报告负例误确认、正例确认率、未知率、首次可靠判断
   时间与 p50/p95/p99。
4. 只有在 B 结果出来后，才生成一版 C；C 不达标则保留 B，并记录失败模式。
