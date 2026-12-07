# 20261207 — PixelCodePolicy 留持观察 MVE

- **状态**：**Inconclusive（数据门禁未通过；真实回放未执行）**
- **决定**：**补数据**。B（现有传统观察器）继续作为唯一离线基线；C 不生成、不评审。
- **范围**：只读数据审计、离线回放检查、实验代码。无整仓集成、无运行时接入、无实机采集/运动。
- **设计**：[design.md](design.md)（重建版，溯源见文首）
- **数据审计**：[data_audit.md](data_audit.md)
- **机器可读审计**：[data/audit.json](data/audit.json)
- **采集/标注要求**：[labeling.md](labeling.md)

> `result.md` **未创建**：设计规定“真实配对回放执行后再填写”；本轮因数据门禁
> 未通过而没有执行，故不以任何合成或未标注结果填充结果文件。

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

## 2. 代码核对（按当前 `origin/main`）

| 仓库 | 版本 | 与实验相关的实现 | 核对结果 |
|---|---|---|---|
| `jcheng-perception` | `7a496cf`（retention 合并于 `36c2917`） | `jcheng_perception_core/retention.py::observe`；`scripts/inhand_retention.py`（ArUco 采集辅助） | 六态分类器存在；`gripper_closed` 永不作为 `HELD`；缺失检测是 `None`/occluded，不是 `False`；28 项专项测试复跑通过 |
| `jcheng-learning` | `b1fe0b5` | `src/jcheng_learning/replay/offline_replay.py`（`replay_observation` / `replay_all`） | 只读观察回放；`motion_authority=none`、`hardware_access=false`；51/51 集已有 DTC 回放证据；本会话复跑 ep_0000 成功 |
| `jcheng-skills` | `93bfea6`（`origin/main`） | `verification.verify_retention` v0.2.0（`skills/verification/verify_retention.yaml`、`providers.py::_verify_retention`） | 消费 `retention.observe` 的六态：`HELD→retained`、`NOT_HELD/SLIPPING→not_retained`、`OCCLUDED/UNKNOWN→unknown`、`INVALID→precondition 拒绝`；`retained` 的 `physical` 仍是 `simulated`；12 条 replay 记录中 **0 条**是 retention |
| `jcheng-benchmark` | `8c7e638`（`origin/main`） | 无 retention suite；最近的是 `skill-replay-agreement-v1`（12 条记录，8 条可比）与 `-by-trial-v1`（8 行 / 3 个 trial group），均为 L4 recorded、未注册阈值 | 没有可复用的留持基准入口；技能回放一致率不等于物理留持 |
| `jcheng-research` | `7835e17`（本分支基点） | 本实验目录 | — |

关键限制（来自 perception 自己的文档，不是本轮推断）：
`docs/RETENTION_OBSERVABILITY.md` 明确写“**没有带标签的 PiPER 在手序列，也没有真实
滑移样本**”；顶部相机只有对**带 tag 的物体**才可能给出在手位姿。现有 51 集演示
**没有 tag、没有物体 id、没有在手窗口标注**。

## 3. 数据门槛结果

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

## 4. 为什么不能先跑 B/C

1. **没有标签**：B/C 的输入可以构造，但评分没有 truth；任何“确认率/误确认率”都会
   是自证。
2. **没有物体身份**：51 集只有任务名“商品整理”；同一 A 区间不能跨物体套用。
3. **没有在手窗口**：连续帧存在，但闭合→抬起→释放的窗口未标；遮挡/丢帧拒绝也
   无法评分。
4. **没有标定绑定**：provenance 只有关节范围；11-29 录制早于 11-30 相机标定包。
5. **B 的输入源不完整**：`retention.observe` 需要存在性/身份/位移特征；现有数据
   没有 tag 序列，也没有经独立验证的检测器输出。用未验证检测器喂 B，会把检测误差
   记到 B 头上。

## 5. 实际运行与可复跑命令

环境：Python 3.12.3、OpenCV 4.6.0（ArUco 可用）、pytest 7.4.4、16 vCPU；无 GPU
参与。以下命令中的路径用环境变量，不在仓库记录本机绝对路径。

```bash
export JCHENG_ROOT=${JCHENG_ROOT:-$HOME/01_Projects/jcheng-robotics}
export DATASET=${DATASET:-$HOME/datasets/jcheng-native/own-real-piper_x-20261129-000004}
export QUALITY=${QUALITY:-$HOME/datasets/own-real-piper_x-20261129-000004.quality.json}
```

### 5.1 数据审计（本轮新增，只读）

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

完整输出：[logs/audit_run.log](logs/audit_run.log)；机器可读结果：[data/audit.json](data/audit.json)。

### 5.2 合成回归（现有实现，不改代码）

```bash
# perception: origin/main 的只读 worktree
git -C "$JCHENG_ROOT/jcheng-perception" worktree add --detach \
  "$JCHENG_ROOT/.worktrees/pcp-perception-20261207" origin/main
cd "$JCHENG_ROOT/.worktrees/pcp-perception-20261207"
python3 -m pytest -q tests/test_retention_observer.py tests/test_inhand_retention.py

# learning: origin/main 的只读 worktree
git -C "$JCHENG_ROOT/jcheng-learning" worktree add --detach \
  "$JCHENG_ROOT/.worktrees/pcp-learning-20261207" origin/main
cd "$JCHENG_ROOT/.worktrees/pcp-learning-20261207"
python3 -m pytest -q tests/test_replay_offline.py
JCHENG_OCU_REAL_DATASET="$DATASET" python3 -m pytest -q tests/test_replay_offline.py

# skills / benchmark: origin/main 的只读 worktree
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
| perception retention（21 feature + 7 synthetic ArUco） | **28 passed**，0.38 s | [logs/perception_retention_tests.log](logs/perception_retention_tests.log) |
| learning replay（合成） | **4 passed, 1 skipped**（缺 `JCHENG_OCU_REAL_DATASET`） | [logs/learning_replay_tests.log](logs/learning_replay_tests.log) |
| learning replay（真实 ep_0000） | 511 帧，digest `sha256:52d33095…`，`OBSERVATION`，`motion_authority=none`，`hardware_access=false` | [logs/learning_replay_ep0000.log](logs/learning_replay_ep0000.log) |
| skills 全套（`origin/main`） | **266 passed**，16.46 s | [logs/skills_tests.log](logs/skills_tests.log) |
| benchmark gate（`origin/main`） | **gate OK** | [logs/benchmark_gate.log](logs/benchmark_gate.log) |
| research gate | **gate OK** | [logs/research_gate.log](logs/research_gate.log) |

真实 ep_0000 的 digest 与 DTC 2026-12-06 批量回放记录一致
（`sha256:52d33095…`），说明回放可复现；这不涉及任何留持判定。

### 5.3 研究仓库门禁

```bash
cd "$JCHENG_ROOT/jcheng-research"   # 或本次工作 worktree
bash scripts/check_repo_gate.sh
```

## 6. 本轮未执行

| 项 | 原因 |
|---|---|
| A 诊断评分 | 没有标签；A 只能逐物体重建区间 |
| B 留持回放 | 没有标签与经独立验证的观测源 |
| C 生成 | 依赖开发示教/标签；数据门禁未过 |
| `result.md` | 真实回放未执行 |
| 整仓集成 / 运行时 / 实机采集 | 超出本轮范围，需另行评审与授权 |

## 7. 交付物与来源缺口

- 本目录：设计、数据审计、审计脚本、脱敏日志、采集/标注要求。
- 调研报告：`reports/20261207-pixel-code-policy.md`（草稿；本轮以外部附件形式提供，未随本目录提交）。
- **附件缺口**：报告引用的 `experiments/20261207-pixel-code-policy/design.md` 与
  `logs/upstream-synthetic-smoke.jsonl` 在工作区与附件中**均不存在**。本目录的
  `design.md` 依据报告 §10–§11 与 Owner 任务书重建，已在文首标注；上游三包冒烟
  记录无法从现有附件复现，未计入本轮结论。
- 原始视频/私有数据留在授权位置；本目录只含聚合计数、哈希与脱敏日志。

## 8. 下一步（补数据）

按 [labeling.md](labeling.md) 采集并独立标注：

1. **10 正 + 10 负**先做可行性筛查；负例至少覆盖“抬起中滑移”“空夹”“闭合后未
   离台”三类。
2. 通过后扩到 **30 正 + 60 负**，按录制会话冻结开发/验证/最终留出，先冻结清单与
   哈希，再跑 B、再生成一版 C。
3. 评分同时报负例误确认、正例确认率、未知率、首次可靠判断中位时间和 p95/p99
   延迟；C 的接受条件见 [design.md](design.md) §6。
4. 若 C 不达门槛：保留 B，记录 C 的失败模式；若 B 在真实负例上误确认 > 0：B 也
   只能作为离线基线，不得升级为“已验证留持观察器”。
