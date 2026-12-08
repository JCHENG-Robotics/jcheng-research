# PiPER X 托盘工位：真实盲测接收、评分与汇报（round 3）

> 运行 2026-12-07（Australia/Perth），离线只读。没有机器人、DDS、相机进程
> 或运动。证据等级 **S** 用于本机可复算的分区计数和测试；历史标签是既有
> 裁决，不是本轮新测量。
>
> 基线：`dd4ad96`；仓库所有者已把 `origin/main` 合入当前分支（`175ed84`），
> 本轮在其上继续。设计：[design.md](design.md)。契约候选：
> [contract-candidate.md](contract-candidate.md)。报告：
> [20261207-hexashell.md](../../reports/20261207-hexashell.md)。

## 结论

| 项 | 结果 |
|---|---|
| 正式 `blind_real` 唯一试次 | **0** |
| 正式可评分 `blind_real` | **0** → 性能 **not_evaluable** |
| 正式 FPR / 坐实召回 | **not_estimable**（分母为 0） |
| 正式样本到位（20/20/10） | **0/0/0 → not_met**，缺口 20/20/10 |
| 回归 `regression` | 2 个唯一试次（P03/P04）：**2/2 真阴性**；仅技能 2/2 假阳性 |
| 历史 `historical` | 6 个唯一试次：6 个真实无效观测（4 有 not_seated 标签、2 标签 unknown） |
| 合成 `synthetic` | 分支 12/12；无效 9/9 |
| 开发 `dev_calibration` | 4/4 技能 verdict 匹配 |
| 先导批 `blind_real_pilot` | 2 个真实历史病例：1 导入、1 导入拒绝；**2 个真实无效观测** |
| 分区评分测试 | **7 passed** |
| 采样包 | 清单、标签模板、证据检查表、一条复跑命令、先导批导入测试 |

核心变化：**正式 20/20/10 只统计 `blind_real`**。P03/P04 只作为
`regression`，历史缺观测病例只作为 `historical`，合成分支/无效只作为
`synthetic`；它们都不再计入正式样本到位数。样本到位与性能判定分开：
当前性能 `not_evaluable`，到位 `not_met`。

## 1. 分区与计数

| 分区 | 唯一试次 | 说明 |
|---|---:|---|
| `regression` | 2 | 12-06 P03/P04，固定回归样本 |
| `historical` | 6 | 12-01 P01/P03/P04、12-04、late-slot、12-05 live2 |
| `blind_real` | **0** | 正式盲测；当前归档没有合格真实试次 |
| `blind_real_pilot` | 2 | 先导批：12-01 P03、12-04 P01，仅测试导入/评分路径 |
| `synthetic_branch` | 12 | 分支回归 |
| `synthetic_invalid` | 9 | 硬门/无效观测回归 |
| `dev_calibration` | 4 | 12-05 静态侧视帧 |
| `not_applicable` | 8 | 未完成放置 |

所有指标按唯一 `trial_id` 计算；重复试次只计一次。同一试次跨
`regression` 与 `blind_real` 出现时标记 `quarantined`，不合并、不进入正式
分母。导入拒绝的真实试次保留在 `blind-rejected.jsonl`，在评分中作为
`invalid_rejected` 出现，不从分母消失。

## 2. 正式性能（`blind_real`）

| 量 | 值 |
|---|---:|
| 可评分唯一试次 | 0 |
| 确认负例（独立 not_seated） | 0 |
| 确认正例（独立 seated） | 0 |
| 真阴性 / 假阳性 / 真阳性 / 假阴性 | 0 / 0 / 0 / 0 |
| FPR | **0/0 → not_estimable** |
| 坐实召回 | **0/0 → not_estimable** |
| 可判率 | **0/0 → not_estimable** |

正式判定：`blind_real.verdict = not_evaluable`，原因是“没有可评分的
`blind_real` 试次”。这不是“0 假阳性”的性能结论，也不是通过。

## 3. 样本到位（与性能分开）

| 类别 | 要求 | 参考标签可用 | 可评分 | 缺口 |
|---|---:|---:|---:|---:|
| 坐实 | 20 | 0 | 0 | 20 |
| 未坐实 | 20 | 0 | 0 | 20 |
| 无效 | 10 | 0 | 0 | 10 |
| 合计 | 50 | 0 | 0 | 50 |

`sample_readiness.verdict = not_met`。分母为 0 的比率一律输出
`not_estimable`，不输出 0%/100%。

分层覆盖（`blind_real`）：

| 分层 | 目标 | 实际 | 缺口 |
|---|---:|---:|---:|
| `seated` | 20 | 0 | 20 |
| `offset_left` | 4 | 0 | 4 |
| `offset_right` | 4 | 0 | 4 |
| `near_threshold` | 4 | 0 | 4 |
| `vertical_fail_lateral_aligned` | 4 | 0 | 4 |
| `invalid` | 10 | 0 | 10 |

## 4. 回归与历史诊断（不计入正式 20/20/10）

### 4.1 `regression`（P03/P04）

| 试次 | 垂直 | 横向 | 预测 | 参考 | 结果 |
|---|---|---|---|---|---|
| `A-20261206-P03` | pass | fail −7.0 mm | `not_seated` | `not_seated` | TN |
| `A-20261206-P04` | pass | fail −6.5 mm | `not_seated` | `not_seated` | TN |

回归诊断：可评分 2，FPR 0/2，坐实召回 0/0（不可估计）；仅
`verify_insertion` 的 skill-only 预测 2/2 假阳性，说明横向门仍必要。

### 4.2 `historical`（缺观测的真实病例）

6 个唯一试次全部是真实无效观测：

- `A-20261201-P03`、`A-20261201-P04`、`A-20261204-P01`、`late-slot-20261201`
  → 参考 `not_seated`，缺侧视；
- `A-20261201-P01`、`live2-20261205` → 参考 `unknown`，缺侧视/无 post。

它们保留 trial ID、证据路径和原因（`missing_side_observation` /
`missing_post_observation`），不进入正式分母。

### 4.3 `synthetic` 与 `dev`

- 合成分支 12/12：双轴通过→seated；任轴超差→not_seated；横向/双轴未评估
  →unknown；年龄缺失→unknown；近阈值 ±2.9→seated；±4.0→not_seated。
- 合成无效 9/9 拒判：missing image、stale、unlinkable、calibration
  mismatch、hash count mismatch、hash mismatch、clock missing、clock
  incomparable、conflict。
- 开发静态帧 4/4 技能 verdict 匹配；seated 帧验收判定 UNKNOWN（横向未评估）。

## 5. 先导批与真实无效观测路径

先导批 [data/sampling-pack/pilot/](data/sampling-pack/pilot/) 复用两个真实
历史病例，不进入正式 20/20/10：

| 试次 | 导入 | 结果 | 原因 |
|---|---|---|---|
| `A-20261201-P03` | **拒绝** | `invalid_rejected` 保留 | `raw_hash_count_mismatch`；标签、证据、时间戳保留 |
| `A-20261204-P01` | 导入 | `invalid_observation` | `unsupported_observation_type` / 缺侧视 |

导入报告：1 导入、1 拒绝、1 real invalid rejected。评分报告：
`blind_real_pilot.invalid_observations = 2`；正式 `blind_real = 0`。
这证明“真实试次 + 观测缺失/导入拒绝”不会从分母消失，并保留可追溯记录。

## 6. 采样包（首批真实试次）

目录：[data/sampling-pack/](data/sampling-pack/)。

| 文件 | 内容 |
|---|---|
| [README.md](data/sampling-pack/README.md) | 使用方式、正式/先导区分、一条复跑命令 |
| [sampling-plan.json](data/sampling-pack/sampling-plan.json) | 20/20/10、分层目标、冻结单位/容差、最小证据 |
| [evidence-checklist.md](data/sampling-pack/evidence-checklist.md) | 每例证据清单、真实无效观测路径 |
| [observations-template.jsonl](data/sampling-pack/observations-template.jsonl) | 观测模板（`blind_real`） |
| [labels-template.json](data/sampling-pack/labels-template.json) | 独立标签模板；不得看到预测 |
| [formal/](data/sampling-pack/formal/) | 正式批次占位（空 batch + 空 labels） |
| [pilot/](data/sampling-pack/pilot/) | 真实历史先导批、导入/拒绝测试 |

每例必须关联：实际放置命令/会话日志、释放后原始侧视帧、时间戳与时钟域、
标定 ID/哈希、试次 ID、独立第二视角/独立测量盲标、`stratum`。正式
`blind_real` 的标签作者不得看到预测或 overlay。

## 7. 回归测试

[tests/test_blind_scoring.py](tests/test_blind_scoring.py)：

1. 补入一个 seated 正例后，坐实召回从不可估计变为 1/1；
2. 20/20/10 达到配额后 readiness 翻转为 `met`，移除 1 个 seated 后回到
   `not_met`；
3. P03/P04 regression 与 synthetic 不计入 `blind_real`；
4. 导入拒绝的真实无效观测保留并计入 invalid；
5. 重复 trial 只计一次；
6. 跨 `regression`/`blind_real` 的同一 trial 被 quarantine；
7. 重复拒绝记录只计一次。

命令：

```bash
cd jcheng-research/experiments/20261207-piper-tray-acceptance
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests
# 7 passed
```

## 8. 复跑命令

```bash
cd jcheng-research/experiments/20261207-piper-tray-acceptance

# 主验证器与分区评分
python3 run_validator.py \
  --workspace-root <workspace> \
  --perception-root <perception-worktree-7a496cf> \
  --skills-root <skills-worktree-93bfea6>

python3 run_evaluator.py \
  --predictions data/predictions.jsonl \
  --references data/references.json \
  --out data

# 先导批导入 + 评分（真实无效观测路径）
python3 blind_import.py \
  --batch data/sampling-pack/pilot/batch.jsonl \
  --labels data/sampling-pack/pilot/labels.json \
  --config data/blind-config.json \
  --workspace-root <workspace> \
  --validator-path run_validator.py \
  --out data/pilot-out

python3 run_validator.py ... \
  --observations data/pilot-out/blind-observations.jsonl \
  --known-trials data/pilot-out/blind-known-trials.json \
  --out data/pilot-out

python3 run_evaluator.py \
  --predictions data/pilot-out/predictions.jsonl \
  --references data/pilot-out/blind-references.json \
  --rejected data/pilot-out/blind-rejected.jsonl \
  --plan data/sampling-pack/sampling-plan.json \
  --out data/pilot-out
```

正式批次用 `data/sampling-pack/formal/batch.jsonl` 和 `labels.json`，命令
见 [sampling-pack/README.md](data/sampling-pack/README.md)。

## 9. 现场需要补的最少证据

1. **20 个独立确认坐实的真实放置**，每个都有释放后侧视和第二个盲标。
2. **20 个独立确认未坐实**，覆盖左偏、右偏、近阈值、垂直超差但横向对齐；
   每个都有侧视和盲标。
3. **10 个真实无效观测**：真实试次 + 缺失/过期/不可判证据 + 原因；导入拒绝
   也要保留 trial ID 和证据路径。
4. 每例：实际放置日志、原始侧视帧及哈希、时间戳/时钟域、标定 ID/哈希。
5. 正式与先导分开；若首批用于调参/校准，登记为 `blind_real_pilot`，正式
   留出另采。

## 10. 限制

- 正式 `blind_real` 为 0；当前没有可报告的真实 FPR 或坐实召回。
- P03/P04 只用于回归，不能重新当作盲测。
- 4 个历史 not_seated 病例缺侧视，只能作为历史无效观测。
- 12-06 标签与操作者注记同源，没有第二视角/第二传感器。
- 横向门仍是实验规则；`verify_insertion` 仍 `lateral_assessed: false`。
- 先导批的两个病例是真实历史病例，但不是新采盲测样本。

## 11. 产物

- [run_evaluator.py](run_evaluator.py)（分区、唯一试次、readiness）
- [blind_import.py](blind_import.py)（拒绝记录、真实 trial/证据校验）
- [tests/test_blind_scoring.py](tests/test_blind_scoring.py)
- [data/summary.json](data/summary.json), [data/evaluation.jsonl](data/evaluation.jsonl), [data/sampling-manifest.json](data/sampling-manifest.json)
- [data/sampling-pack/](data/sampling-pack/)
- [data/pilot-out/](data/pilot-out/)（先导批导入/评分）
- [data/regression-diff.json](data/regression-diff.json)
