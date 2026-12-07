# PiPER X 托盘工位：独立入槽验收离线验证器（结果，round 2）

> 运行 2026-12-07（Australia/Perth），离线只读。没有机器人、DDS、相机进程
> 或运动。证据等级 **S** 用于本机可复算的验证器/评估器计数；历史标签本身
> 是既有裁决，不是本轮新测量。
>
> 设计：[design.md](design.md)。MVE-0：
> [../20261207-hexashell/result.md](../20261207-hexashell/result.md)。报告：
> [20261207-hexashell.md](../../reports/20261207-hexashell.md)。
> 上一轮提交：`1c2d7db`；本轮在其上修改判定矩阵、评分分母和盲测导入。

## 结论

| 项 | 结果 |
|---|---|
| 全量观测 / 唯一试次 | 42 / 41 |
| 实际放置、有侧视观测 | **2**（12-06 P03/P04） |
| 组合判定（技能 + 横向门） | **2/2 真阴性**，0 假阳性 |
| 仅 `verify_insertion` depth | **2/2 假阳性**（横向 6–7 mm 未评估） |
| 确认未坐实分母 | **6**（2 有侧视 + 4 缺侧视） |
| 确认坐实分母 | **0** → 坐实召回 **不可估计** |
| 组合假阳性率 | **0/6 = 0.0** |
| 仅技能假阳性率 | **2/6 = 0.3333** |
| 可判率（确认负例） | **2/6 = 0.3333** |
| UNKNOWN 率（确认负例） | **4/6 = 0.6667** |
| 静态标定帧 | **4/4** 技能 verdict 精确匹配；seated 帧的验收判定为 UNKNOWN（横向未评估） |
| 合成分支回归 | **12/12** |
| 无效观测 | **9/9 拒判**；真实无效观测 **0** |
| 盲测导入 | 13 行 → **10 唯一试次**；1 重复折叠、1 冲突拒绝 |
| 盲测评分 | 回归 P03/P04 **2/2 真阴性**；合成分支 **8/8**；无 blind real |
| 20/20/10 样本到位 | 参考标签 0/6/0；可评分 0/2/0 → **not_met** |
| 性能判定 | **inconclusive**（无坐实正例、仅 2 个可评分负例） |

本轮最重要的两个结果：

1. **判定矩阵修正后，P03/P04 仍是 `not_seated`**（回归保留）。静态 seated
   帧从旧的 `seated` 变为 `UNKNOWN`，因为横向未评估；它的技能 verdict 仍是
   `seated`，开发集匹配仍 4/4。
2. **评分器按唯一试次计算**：假阳性分母是 6 个独立确认负例，不是 2 个有侧视
   的病例。组合 FPR 0/6；仅技能 FPR 2/6。坐实召回 0/0 → 不可估计。

## 1. 判定矩阵

验证器对每个可判观测输出：

| 垂直 | 横向 | 判定 |
|---|---|---|
| pass | pass | **seated** |
| fail | pass / fail / unassessed | **not_seated** |
| pass | fail | **not_seated** |
| pass | unassessed | **UNKNOWN**（`unassessed:lateral`） |
| unassessed | pass | **UNKNOWN**（`unassessed:vertical`） |
| unassessed | unassessed | **UNKNOWN**（`unassessed:vertical+lateral`） |

任何以下硬门先于轴判定，命中即 `UNKNOWN`：

- 原始文件缺失、原始哈希缺失/不匹配、`raw_paths` 与 `raw_sha256` 数量不一致；
- 标定文件缺失或哈希不匹配；
- 时钟域缺失或不可比；
- 观测年龄缺失（保持 `null`，不回填默认值）；
- 观测过期（`age_ms > max_age_ms`）；
- 无法关联试次；
- 同一试次的多条观测给出冲突判定。

`verify_insertion` 的 `lateral_assessed` 仍为 false；横向门是实验规则
（`|dy| <= 3 mm`），不是产品能力。

## 2. 回归前后差异

对比 `1c2d7db` 的 `predictions.jsonl` 与本轮结果（[data/regression-diff.json](data/regression-diff.json)）：

| 项 | 数量 |
|---|---:|
| 前唯一试次 | 25 |
| 后唯一试次 | 41 |
| 不变 | 24 |
| 变化 | **1** |
| 新增 | 16 |
| 移除 | 0 |

变化项只有：

| 试次 | 前 | 后 | 原因 |
|---|---|---|---|
| `dev-20261205-seated` | `seated` | `unknown` | 横向未评估；双轴规则要求两轴都评估且通过 |

P03/P04 回归保留：

| 试次 | 前 | 后 | 技能 verdict |
|---|---|---|---|
| `A-20261206-P03` | `not_seated` | `not_seated` | `seated` |
| `A-20261206-P04` | `not_seated` | `not_seated` | `seated` |

前一轮的 26 行预测只覆盖 25 个唯一试次（`invalid-conflict` 两行）；本轮新增
4 个硬门无效用例和 12 个合成分支用例。

## 3. 逐试次结果（实际放置）

全量 41 行见 [data/evaluation.jsonl](data/evaluation.jsonl)。实际放置与缺观测
病例：

| 试次 | 组 | 垂直 | 横向 | 预测 | 参考 | 结果 | 原因 |
|---|---|---|---|---|---|---|---|
| `A-20261206-P03` | linked | pass | fail (−7.0 mm) | `not_seated` | `not_seated` | **TN** | 技能 seated，横向失败 |
| `A-20261206-P04` | linked | pass | fail (−6.5 mm) | `not_seated` | `not_seated` | **TN** | 同上 |
| `A-20261201-P03` | missing | — | — | `unknown` | `not_seated` | abstain | 缺侧视 |
| `A-20261201-P04` | missing | — | — | `unknown` | `not_seated` | abstain | 缺侧视 |
| `A-20261204-P01` | missing | — | — | `unknown` | `not_seated` | abstain | 缺侧视 |
| `late-slot-20261201` | missing | — | — | `unknown` | `not_seated` | abstain | 缺 post |
| `A-20261201-P01` | missing | — | — | `unknown` | `unknown` | not scored | 参考不可判 |
| `live2-20261205` | missing | — | — | `unknown` | `unknown` | not scored | 无 post |

8 个未完成放置的病例（pick 失败、refused、partial、pick-only）记
`not_applicable`，不进入物理分母。

## 4. 评分器分母（唯一试次）

| 量 | 值 |
|---|---:|
| 确认负例 | 6 |
| 确认正例 | 0 |
| 有侧视的可评分实际放置 | 2 |
| 有参考标签但缺侧视 | 4 |
| 真阴性 | 2 |
| 假阳性（组合） | 0 |
| 拒判（UNKNOWN） | 4 |
| 假阳性（仅技能） | 2 |
| 组合 FPR | **0/6 = 0.0** |
| 仅技能 FPR | **2/6 = 0.3333** |
| 可判率 | **2/6 = 0.3333** |
| UNKNOWN 率 | **4/6 = 0.6667** |
| 坐实召回 | **0/0 → not estimable** |
| 漏检率（正例） | **0/0 → not estimable** |

`判据`：确认负例 = 有独立 `not_seated` 标签的唯一试次；确认正例 = 有独立
`seated` 标签的唯一试次。分母为 0 时输出 `not_estimable`，不输出 0%/100%。
`样本到位`与`性能判定`分开：本轮性能 `inconclusive`，样本到位 `not_met`。

## 5. 开发集、无效观测与合成分支

| 组 | 试次 | 结果 |
|---|---:|---|
| 静态标定帧 | 4 | 技能 verdict 4/4（empty / rim24 / rim44 / seated）；seated 帧验收判定 UNKNOWN（横向未评估） |
| 合成无效观测 | 9 | 9/9 拒判：missing image、stale、unlinkable、calibration mismatch、hash count mismatch、hash mismatch、clock missing、clock incomparable、conflict |
| 合成分支 | 12 | 12/12：双轴通过→seated；任轴超差→not_seated；横向/双轴未评估→unknown；年龄缺失→unknown；近阈值 ±2.9→seated；±4.0→not_seated |
| 真实无效观测 | 0 | 未覆盖 |
| 未完成放置 | 8 | not_applicable |

合成正例只验证代码分支，不进入物理分母。静态 seated 帧是标定参考本身，不是
执行。

## 6. 盲测导入、去重与评分

冻结配置：[data/blind-config.json](data/blind-config.json)。冻结内容：
验证器 SHA-256、`verify_insertion@0.2.0`、`side_slot_check` 7a496cf、
`side_depth.py` SHA-256、两个标定哈希、坐标方向（cell +y）、单位（mm / mm /
m / px）、候选容差（横向 3 mm、垂深 1 mm、drop 54/15 px）。

盲测批次：[data/blind-batch.jsonl](data/blind-batch.jsonl)（13 行），标签单独在
[data/blind-labels.json](data/blind-labels.json)。导入报告：
[data/blind-out/blind-import-report.json](data/blind-out/blind-import-report.json)。

| 项 | 值 |
|---|---:|
| 原始行 | 13 |
| 导入唯一试次 | 10 |
| 重复折叠 | 1 |
| 冲突拒绝 | 1 |
| 回归 | 2（P03/P04） |
| blind synthetic | 8 |
| blind real | **0** |

导入后评分（[data/blind-out/summary.json](data/blind-out/summary.json)）：

| 项 | 结果 |
|---|---|
| P03/P04 | 2/2 真阴性；仅技能 2/2 假阳性 |
| 合成分支 | 8/8 |
| 确认负例 / 正例 | 2 / 0 |
| 组合 FPR | 0/2 |
| 坐实召回 | 不可估计 |
| 样本到位 | 0/2/0 → not_met |
| 盲测流水线 | **passed**（导入、去重、冲突拒绝、评分均跑通） |

盲测覆盖表（[data/blind-out/blind-run-summary.json](data/blind-out/blind-run-summary.json)）：

| 分层 | 合成 | 真实 | 缺口 |
|---|---:|---:|---|
| 左偏 | 1 | 0 | 无真实左偏 |
| 右偏 | 1 | 0 | 无真实右偏 |
| 阈值附近 | 2 | 0 | 无真实近阈值 |
| 垂直超差、横向对齐 | 2 | 0 | 无真实病例 |
| 双轴通过 | 1 | 0 | 无真实坐实 |
| 横向未评估 | 1 | 0 | 仅分支 |
| 年龄缺失 | 1 | 0 | 仅分支 |
| 独立确认坐实实际放置 | 0 | **0** | **最大缺口** |
| 真实无效观测 | 0 | **0** | **未覆盖** |

## 7. 样本到位（与性能分开）

按符合预注册条件的**唯一试次**计算，合成用例不计入：

| 类别 | 要求 | 参考标签可用 | 可评分（有侧视） |
|---|---:|---:|---:|
| 坐实 | 20 | 0 | 0 |
| 未坐实 | 20 | 6 | 2 |
| 无效 | 10 | 0 | 0 |
| 合计 | 50 | 6 | 2 |

`sample_readiness.verdict = not_met`。当前 20/20/10 差距：缺 20 个坐实、14 个
未坐实、10 个真实无效；其中 4 个已确认未坐实缺侧视，不能进入可评分分母。

## 8. 最小字段与契约候选

判定矩阵需要的最小观测字段：

| 组 | 字段 |
|---|---|
| 试次 | `trial_id`, `session_id`, `attempt_id` |
| 技能 | `skill_id`, `skill_version`, `binding_id` |
| 观测 | `source`, `raw_paths[]`, `raw_sha256[]`（数量必须相等） |
| 时间 | `capture_time`, `clock_domain`, `clock_comparable`, `age_ms`, `max_age_ms`（缺失保持 null） |
| 标定 | `calibration_id`, `calibration_sha256` |
| 质量 | `frames`, `bottom_sigma_mm`, `visible`, `valid` |
| 垂直 | `bottom_mm` / `expected_bottom_mm` / `tolerance_mm` 或 `contour_drop_px` + 两个边界 |
| 横向 | `lateral_dy_mm`, `lateral_tolerance_mm`, `lateral_assessed` |
| 输出 | `vertical_assessed/pass`, `lateral_assessed/pass`, `verdict`, `unknown_reasons[]`, `evidence_class` |

现有 `skill-invocation.v1` 的 observation 只有 `source/stamp_s/age_ms/valid`；
`verify_insertion` 输出 `lateral_assessed: false` 且没有横向误差；`skill-result.v1`
的 evidence 没有原始引用哈希。候选提案见
[contract-candidate.md](contract-candidate.md)，只在 `jcheng-interfaces` 现有
评审流程中提出，未改产品 schema。

## 9. 可复跑命令

```bash
cd jcheng-research/experiments/20261207-piper-tray-acceptance

# 主验证器与评分器
python3 run_validator.py \
  --workspace-root <workspace> \
  --perception-root <perception-worktree-7a496cf> \
  --skills-root <skills-worktree-93bfea6>

python3 run_evaluator.py \
  --predictions data/predictions.jsonl \
  --references data/references.json \
  --out data

# 回归前后差异
python3 compare_regression.py \
  --before data/regression-before.jsonl \
  --after data/predictions.jsonl \
  --out data/regression-diff.json \
  --before-commit 1c2d7db

# 盲测导入、评分、合并报告
python3 blind_import.py \
  --batch data/blind-batch.jsonl \
  --labels data/blind-labels.json \
  --config data/blind-config.json \
  --workspace-root <workspace> \
  --validator-path run_validator.py \
  --out data/blind-out

python3 run_validator.py ... \
  --observations data/blind-out/blind-observations.jsonl \
  --known-trials data/blind-out/blind-known-trials.json \
  --out data/blind-out

python3 run_evaluator.py \
  --predictions data/blind-out/predictions.jsonl \
  --references data/blind-out/blind-references.json \
  --out data/blind-out

python3 blind_report.py \
  --import-report data/blind-out/blind-import-report.json \
  --score-summary data/blind-out/summary.json \
  --out data/blind-out/blind-run-summary.json
```

固定版本：`side_slot_check.py` @ perception `7a496cf84fc38b06231abc9cf4a55cf38980ffb0`；
`verification.verify_insertion@0.2.0` @ skills `93bfea6ac0891f593d4cfc7cfe121fbb18cac681`；
操作侧 `side_depth.py` SHA-256 `21e804d2…`；标定 `seated_20261206.json`
`894113bb…`；12-05 侧视参考 `f3f003c6…`。

## 10. 限制

- 只有 2 个可评分的真实放置病例，都是 12-06 的横向偏位；没有坐实正例。
- 4 个确认未坐实病例缺侧视；验证器只能拒判，不能检出。
- 12-06 的侧深标签与操作者注记同源，没有第二视角/第二传感器。
- 横向门是实验规则，不是产品能力；`verify_insertion` 仍不评估横向。
- 9 个无效观测和 12 个分支用例都是合成；真实无效观测为 0。
- 静态标定帧只用于开发/校准；seated 帧是参考本身。
- 无真实运动、无授权；不能把离线结果写成硬件验收。

## 11. 产物

- [design.md](design.md), [contract-candidate.md](contract-candidate.md)
- [run_validator.py](run_validator.py), [run_evaluator.py](run_evaluator.py), [compare_regression.py](compare_regression.py)
- [blind_import.py](blind_import.py), [blind_report.py](blind_report.py)
- [data/observations.jsonl](data/observations.jsonl), [data/references.json](data/references.json), [data/known-trials.json](data/known-trials.json)
- [data/predictions.jsonl](data/predictions.jsonl), [data/evaluation.jsonl](data/evaluation.jsonl)
- [data/summary.json](data/summary.json), [data/sampling-manifest.json](data/sampling-manifest.json), [data/validator-summary.json](data/validator-summary.json)
- [data/regression-before.jsonl](data/regression-before.jsonl), [data/regression-diff.json](data/regression-diff.json)
- [data/blind-config.json](data/blind-config.json), [data/blind-batch.jsonl](data/blind-batch.jsonl), [data/blind-labels.json](data/blind-labels.json)
- [data/blind-out/blind-import-report.json](data/blind-out/blind-import-report.json), [data/blind-out/summary.json](data/blind-out/summary.json), [data/blind-out/blind-run-summary.json](data/blind-out/blind-run-summary.json)
