# PiPER X 托盘工位：独立入槽验收离线验证器（结果）

> 运行 2026-12-07（Australia/Perth），离线只读。没有机器人、DDS、相机进程
> 或运动。证据等级 **S** 用于本机可复算的验证器/评估器计数；历史标签本身
> 是既有裁决，不是本轮新测量。
>
> 设计：[design.md](design.md)。MVE-0：
> [../20261207-hexashell/result.md](../20261207-hexashell/result.md)。报告：
> [20261207-hexashell.md](../../reports/20261207-hexashell.md)。

## 结论

| 项 | 结果 |
|---|---|
| 能关联到实际放置且有释放后侧视观测 | **2 例**（12-06 P03/P04） |
| 组合验证器（技能 + 横向门） | **2/2 真阴性**，0 假阳性 |
| 仅 `verify_insertion` depth 模式 | **2/2 假阳性**（把横向 6–7 mm 偏位判成 seated） |
| 缺侧视观测的确认未坐实病例 | 4 例（12-01 P03/P04、12-04、late-slot）→ **4 次拒判**，0 假阳性 |
| 静态标定帧（开发/校准） | **4/4** 精确分类（empty / rim24 / rim44 / seated） |
| 无效观测测试 | **5/5 拒判**（缺失图像、过期、未关联、标定冲突、观测冲突） |
| 独立确认坐实正例 | **0** → 坐实召回 **不可估计** |
| 正式 20/20/10 目标 | **未达到** → **inconclusive** |

本轮最重要的发现：**`verification.verify_insertion@0.2.0` 的 depth 模式只比较
垂直深度，`lateral_assessed` 恒为 false；12-06 的两次托盘在垂直方向距离参考
只有 0.1 mm，但横向偏 6–7 mm。仅用技能会把两次失败都判成 seated。** 加上一条
声明式横向门（`|dy| <= 3 mm`）后，两例都变成 not_seated。这个横向字段是当前
跨仓契约的缺口，不是验证器的装饰。

## 1. 两路输入的实现

| 路径 | 文件 | 内容 |
|---|---|---|
| 验证器 | [data/observations.jsonl](data/observations.jsonl) | 26 条观测；带 `trial_id`、原始路径/哈希、标定路径/哈希、时间戳来源、link 状态、质量；**不含标签** |
| 验证器 | [data/known-trials.json](data/known-trials.json) | 已知 trial ID（仅 ID，无标签） |
| 评估器 | [data/references.json](data/references.json) | 冻结的人工裁决/独立测量；验证器不读取 |
| 验证器输出 | [data/predictions.jsonl](data/predictions.jsonl) | 预测、技能 verdict、横向 `dy`、拒判理由、证据质量 |
| 评估器输出 | [data/evaluation.jsonl](data/evaluation.jsonl) | 预测 vs 标签、逐例差异 |
| 汇总 | [data/summary.json](data/summary.json) | 计数与所有分母 |
| 采样清单 | [data/sampling-manifest.json](data/sampling-manifest.json) | 现有病例与 20/20/10 缺口 |

验证器没有导入或读取 `references.json`；评估器只读 `predictions.jsonl` 与
`references.json`。两者只在评分阶段按 `trial_id` 合并。

## 2. 逐例结果（实际放置病例）

| 病例 | 观测 | 执行 | 参考标签 | 验证器预测 | 技能 verdict | 差异 |
|---|---|---|---|---|---|---|
| `A-20261206-P03` | 原始深度 4 帧 | `COMPLETED` | `not_seated` | `not_seated`（横向 −7.0 mm） | `seated` | 技能漏掉横向；横向门纠正 |
| `A-20261206-P04` | 原始深度 4 帧 | `COMPLETED` | `not_seated` | `not_seated`（横向 −6.5 mm） | `seated` | 同上 |
| `A-20261201-P01` | 仅顶视/overlay | `COMPLETED` | `unknown` | `unknown`（missing side） | — | 参考本身不可判 |
| `A-20261201-P03` | 仅顶视 crop | `COMPLETED` | `not_seated` | `unknown`（missing side） | — | 拒判，未检出 |
| `A-20261201-P04` | 仅顶视 crop | `COMPLETED` | `not_seated` | `unknown`（missing side） | — | 拒判，未检出 |
| `A-20261204-P01` | 仅顶视 | `COMPLETED` | `not_seated` | `unknown`（missing side） | — | 拒判，未检出 |
| `late-slot-20261201` | 无图像 | `COMPLETED` | `not_seated` | `unknown`（missing post） | — | 拒判，未检出 |
| `live2-20261205` | 无 post | `COMPLETED` | `unknown` | `unknown`（missing post） | — | 参考无标签 |

未完成放置的 8 例（pick 失败、refused、partial、pick-only）记
`not_applicable`，不进入分母。

### 2.1 12-06 原始深度重算

验证器用操作侧 `side_depth.py` 从 `post_*/depth_00..03.raw` 重算，不读
`measure.json` 的 `seated` 字段。与归档测量的差异如下（归档仅作一致性核对）：

| 病例 | bottom mm | front_z mm | centre_x mm | width mm | dy mm | dz mm | 与归档最大差 |
|---|---:|---:|---:|---:|---:|---:|---:|
| P03 / run3 | 4.38 | 329.0 | 12.57 | 116.83 | −7.0 | −0.08 | 0.11 mm |
| P04 / run4 | 4.37 | 328.5 | 12.05 | 115.10 | −6.5 | −0.09 | 1.30 mm（width） |

`verify_insertion` depth 输入：measured `bottom_mm/1000`，expected 参考
`bottom_mm/1000 = 0.00446`，tolerance `0.001`。两例的垂直误差 0.08/0.09 mm，
技能判 `seated`。横向门 `|dy| <= 3 mm` 两例失败，组合判 `not_seated`。

如果只报告技能结果，这两例就是 2/2 假阳性；这正是“执行完成不等于坐实”的
技能层复现。

## 3. 开发/校准集（不计入分母）

12-05 的四个静态帧只用于校准：

| 帧 | drop px | 技能 verdict | 已知状态 | 一致 |
|---|---:|---|---|---|
| `side_empty.png` | 0 | `empty` | empty | ✓ |
| `sideA.png` | 24 | `rim_blocked` | rim24 | ✓ |
| `sideB.png` | 44 | `rim_blocked` | rim44 | ✓ |
| `side.png` | 68 | `seated` | seated（标定参考本身） | ✓ |

四个帧共享同一会话、同一空槽参考和同一轮廓谓词；它们不是四次执行，不能
进入 20/20/10 分母。

## 4. 无效观测与拒判

5 个预登记无效病例全部 `unknown`：

| 病例 | 触发 | 结果 |
|---|---|---|
| `invalid-missing-image` | 原始路径不存在 | unknown |
| `invalid-stale` | `age_ms=900 > 500` | unknown |
| `invalid-unlinkable` | trial 不在 known set / link 未建立 | unknown |
| `invalid-calibration-mismatch` | 标定哈希不匹配 | unknown |
| `invalid-conflict` | 同一 trial 两帧给出 seated 与 rim | unknown |

这些是合成元数据退化，不是物理无效观测；只证明拒判路径，不进入 20/20/10
的物理分母。

## 5. 分母与正式目标

| 分母 | 数值 |
|---|---:|
| 实际放置、有侧视观测 | 2 |
| 实际放置、缺侧视观测 | 4（+1 无 post，1 参考 unknown） |
| 确认未坐实 | 6 |
| 确认坐实 | **0** |
| 物理无效观测 | 0（合成 5） |
| 组合假阳性 | 0/2 |
| 仅技能假阳性 | **2/2** |
| 坐实召回 | **不可估计**（0 个正例） |

正式目标仍是 20 次确认坐实、20 次确认未坐实、10 次无效观测。当前可用
0 / 6 / 0，**未达到，登记 inconclusive**。当前结果足以证明“仅技能”会在
横向偏位上产生假阳性，但不足以估计部署后的漏检/召回率。

## 6. 最小字段（单工位结果）

从这两例和四个标定帧，验证器实际需要的最小字段是：

| 组 | 字段 |
|---|---|
| 试次身份 | `trial_id`, `session_id`, `attempt_id` |
| 技能身份 | `skill_id`, `skill_version`, `binding_id` |
| 观测来源 | `source`（side_view / depth_probe / top_view）, `raw_paths[]`, `raw_sha256[]` |
| 时间 | `capture_time_utc`, `clock_domain`, `received_time`, `age_ms`, `max_age_ms` |
| 标定 | `calibration_id`, `calibration_sha256`, `camera/fixture_version` |
| 质量 | `frames`, `bottom_sigma_mm`, `visible`, `valid` |
| 垂直 | `bottom_mm`, `expected_bottom_mm`, `vertical_tolerance_mm`（或 `contour_drop_px` + 两个边界） |
| 横向 | **`lateral_dy_mm`, `lateral_tolerance_mm`, `lateral_assessed`** |
| 输出 | `verdict`, `reason`, `unknown_reasons[]`, `evidence_class` |

现有 `skill-invocation.v1` 的 observation 只有 `source/stamp_s/age_ms/valid`；
`verify_insertion` 的输出只有 `lateral_assessed: false`，没有横向误差。
`skill-result.v1` 的 evidence 只有 `class/simulated/note`，没有原始引用哈希。
这三处是本轮确认的契约缺口。候选提案见
[contract-candidate.md](contract-candidate.md)，只在 `jcheng-interfaces` 现有
评审流程中提出，不在本实验改产品 schema。

## 7. 命令

```bash
cd jcheng-research/experiments/20261207-piper-tray-acceptance

# 验证器：只读 observations + known-trials
python3 run_validator.py \
  --workspace-root <workspace> \
  --perception-root <perception-worktree-7a496cf> \
  --skills-root <skills-worktree-93bfea6>

# 评估器：只读 predictions + references
python3 run_evaluator.py \
  --predictions data/predictions.jsonl \
  --references data/references.json \
  --out data
```

固定版本：

| 组件 | 版本 |
|---|---|
| `jcheng-perception` `side_slot_check.py` | `7a496cf84fc38b06231abc9cf4a55cf38980ffb0` |
| `jcheng-skills` `verification.verify_insertion` | `0.2.0` @ `93bfea6ac0891f593d4cfc7cfe121fbb18cac681` |
| 操作侧 `side_depth.py` | `ckw_labpick` 本地只读，SHA-256 记在 [data/validator-summary.json](data/validator-summary.json) |
| 标定 `seated_20261206.json` | `sha256:894113bb…` |
| 12-05 侧视参考 `side_ref.json` | `sha256:f3f003c6…` |

## 8. 证据缺口

1. **没有独立确认的坐实正例**：12-01 P01 只有作者声明和 overlay，MVE-0B
   已判 UNKNOWN；12-05 的 seated 帧是标定参考，不是执行。
2. **确认未坐实的 6 例里只有 2 例有侧视观测**；12-01 P03/P04、12-04、
   late-slot 缺侧视，验证器只能拒判，不能检出。
3. **12-06 的侧深标签与操作者注记来自同一会话、同一作者**；没有第二视角
   或第二传感器。
4. **无效观测物理样本为 0**；5 个是合成元数据退化。
5. **横向门是实验规则**；`verify_insertion` 不评估横向。要进入产品契约，
   必须先有经过评审的 `lateral_error_m`/`lateral_tolerance_m` 字段。
6. **12-06 原始深度重算与归档测量的 width 差 1.3 mm**；不改变 verdict，
   但说明需要固定重算版本和容差。

## 9. 限制

- 只有单工位、单托盘规格、单侧视相机；不能外推到其他工位/托盘。
- 侧视轮廓的 0/24/44/68 px 阈值来自同一会话；不是通用常数。
- 12-06 的侧深测量与操作者注记同源；不是独立双盲。
- 静态标定帧只用于开发/校准，不能计入执行分母。
- 没有真实运动、没有授权；本轮不使用任何实机结果。

## 10. 产物

- [design.md](design.md), [contract-candidate.md](contract-candidate.md)
- [run_validator.py](run_validator.py), [run_evaluator.py](run_evaluator.py)
- [data/observations.jsonl](data/observations.jsonl), [data/known-trials.json](data/known-trials.json), [data/references.json](data/references.json)
- [data/predictions.jsonl](data/predictions.jsonl), [data/evaluation.jsonl](data/evaluation.jsonl)
- [data/summary.json](data/summary.json), [data/sampling-manifest.json](data/sampling-manifest.json), [data/validator-summary.json](data/validator-summary.json)
