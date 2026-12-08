# 契约候选：托盘入槽的独立观测与横向字段

> 状态：**候选，未接受**。2026-12-07。只记录本轮单工位结果暴露的字段缺口；
> 不修改 `jcheng-skills`、`jcheng-interfaces` 或任何产品 schema。
> 按现有评审流程在 `jcheng-interfaces` 提 proposal，接受后再由 skills 采
> 用、applications/benchmark 消费。

## 1. 触发证据

- `verification.verify_insertion@0.2.0` depth 模式只比较垂直深度；
  `lateral_assessed` 恒为 `false`，输出没有横向误差。
- 12-06 P03/P04：垂直误差 0.08/0.09 mm（技能判 `seated`），横向 `dy` −7.0/
  −6.5 mm（参考 `not_seated`）。仅技能预测 **2/2 假阳性**；加
  `|dy| <= 3 mm` 门后 **2/2 真阴性**。
- 现有 `skill-invocation.v1` 的 `observation` 只有 `source/stamp_s/age_ms/
  valid`；没有标定 ID/哈希、原始引用哈希、帧数/噪声、横向字段。
- 现有 `skill-result.v1` 的 `evidence` 只有 `class/simulated/note`；没有
  原始引用或测量版本。

## 2. 目标

让一个独立的入槽验收能够回答：

1. 这条观测属于哪个试次、哪个技能/binding？
2. 它用哪一版标定、哪一版原始帧、什么时钟域？
3. 垂直和横向分别是什么、各自容差多少？
4. 如果不可判，是哪一类不可判（缺失、过期、未关联、标定冲突、观测冲突、
   质量不足）？

## 3. 建议的最小字段（候选）

### 3.1 observation 块（扩展 `skill-invocation.v1`，全部 optional）

在 v1 schema 中新增可选字段是向后兼容的；把任何一项变成 required 都是
breaking，必须走新版本。建议先全部 optional，由 `verify_insertion` 的
`verification_mode` 决定哪些必填。

| 字段 | 类型 | 单位 | 说明 |
|---|---|---|---|
| `observation_id` | string | — | 观测 ID，与 trial/skill 解耦 |
| `trial_id` / `attempt_id` / `session_id` | string | — | 试次关联；至少一个 |
| `source` | enum | — | `side_view` / `depth_probe` / `top_view` / `operator` / `unknown` |
| `raw_refs` | list | — | `[{path, sha256, frame_index}]`；原始帧/文件引用 |
| `capture_time` | string | ISO 8601 | 原始观测时间；带时区 |
| `clock_domain` | string | — | 例如 `orin_monotonic` / `host_utc` |
| `received_time` | string | ISO 8601 | 消费时间 |
| `age_ms` / `max_age_ms` | integer | ms | 新鲜度 |
| `calibration_id` | string | — | 标定版本/会话 ID |
| `calibration_sha256` | string | — | 标定文件哈希 |
| `quality.frames` | integer | count | 平均帧数 |
| `quality.bottom_sigma_mm` | number | mm | 底边噪声 |
| `quality.visible` / `quality.valid` | boolean | — | 可见/有效 |
| `lateral_dy_mm` | number | mm | 横向偏位（cell y） |
| `lateral_tolerance_mm` | number | mm | 声明容差 |
| `lateral_assessed` | boolean | — | 是否实际评估了横向 |

### 3.2 `verify_insertion` 输出

| 字段 | 类型 | 说明 |
|---|---|---|
| `verdict` | enum | 现有 `seated/partial_insertion/rim_blocked/empty/unknown/observation_invalid` |
| `depth_error_m` / `contour_drop_px` | number | 现有 |
| `lateral_error_mm` | number | 新增；未评估时 `null` |
| `lateral_tolerance_mm` | number | 新增 |
| `lateral_assessed` | boolean | 现有 `false`；有横向测量时可为 `true` |
| `observation_ref` | object | 新增；`observation_id` + `raw_refs` 哈希 |

### 3.3 不可判原因

建议统一一个 `unknown_reasons` 枚举，至少包括：

`missing_image`, `stale_observation`, `unlinkable_trial`,
`calibration_missing`, `calibration_mismatch`, `raw_hash_mismatch`,
`conflicting_observations`, `quality_insufficient`, `unsupported_source`.

这比只返回 `unknown` 更适合评估器统计拒判原因；不影响现有失败码。

## 4. 语义边界

- `verification.verify_insertion` 仍是测量消费者：不取图、不动机械臂、
  不持有 lease、不成为 motion authority。
- `lateral_dy_mm` 由测量源提供；skills 只做阈值比较，不估计横向。
- `seated` 仍不等于“任务完成/无泄漏/免检”；任务级成功仍由 applications
  和独立评估器判断。
- 原始帧/图像留在授权位置；契约只携带引用和哈希，不携带图像本体。
- `evidence_class` 仍区分 `hardware/offline/replay/mock`；回放/合成结果
  不能因为字段齐全而升级为硬件证据。

## 5. 兼容与评审

1. 在 `jcheng-interfaces` 提 proposal：新增 optional 字段 + `unknown_reasons`
   枚举；附本轮 `observations.jsonl`/`predictions.jsonl` 的脱敏样本。
2. 评审通过后发新 tag、重生成 manifest；skills 在下一版
   `skill-invocation.v1`/`skill-result.v1` 中采用。
3. applications/benchmark 只在 tag 被锁进 ecosystem lock 后消费。
4. 在字段被接受前，本实验的横向门只存在于 research，不得写成产品能力。

## 6. 开放问题

- `lateral_dy_mm` 的符号/坐标系：cell +y 还是相机图像方向？本轮按
  `side_depth.compare` 的 cell +y 记录。
- 横向容差 3 mm 来自单工位单会话；是否应按托盘/间隙分档？
- `top_view` 是否应作为独立 source，还是只允许 side/depth 两种？
- 标定 ID 由哪个仓库签发（perception 的 calibration evidence 还是 system
  的 cell registry）？
- `quality.bottom_sigma_mm` 的阈值是否应按相机/距离标定，而不是固定 1 mm？
- 多观测冲突时，是 skills 返回 `unknown`，还是由评估器聚合？本实验在
  验证器侧聚合为 `conflicting_observations`。

## 7. Round-2 additions（判定与盲测导入）

双轴判定需要把“评估过”与“通过”分开，而不仅是给一个 verdict：

| 字段 | 类型 | 说明 |
|---|---|---|
| `vertical_assessed` | boolean | 垂直轴是否有有效测量 |
| `vertical_pass` | boolean / null | 垂直是否在容差内 |
| `lateral_assessed` | boolean | 横向轴是否有有效测量 |
| `lateral_pass` | boolean / null | 横向是否在容差内 |
| `decision` | enum | `seated` / `not_seated` / `unknown` |
| `unknown_reasons` | list | 硬门与未评估原因 |

判定规则：两轴都 `assessed=true` 且 `pass=true` → `seated`；任一轴
`assessed=true` 且 `pass=false` → `not_seated`；其余 → `unknown`。硬门
（`missing_image`、`raw_hash_count_mismatch`、`raw_hash_missing`、
`raw_hash_mismatch`、`calibration_mismatch`、`clock_missing`、
`clock_incomparable`、`observation_age_missing`、`stale_observation`、
`unlinkable_trial`、`conflicting_observations`）命中即 `unknown`。

`observation` 块还需要：

| 字段 | 类型 | 说明 |
|---|---|---|
| `clock_domain` | string | 观测时钟域 |
| `clock_comparable` | boolean / null | 是否与执行时钟可比 |
| `raw_paths` / `raw_sha256` | list | 必须等长；逐项核对 |
| `age_ms` | integer / null | 缺失时保持 null，不回填 |
| `quality.frames` | integer | 帧数 |
| `quality.bottom_sigma_mm` | number | 底边噪声 |

盲测导入的额外约束：观测与标签分文件；`trial_id` 去重；相同内容折叠，不同
内容拒绝，不做合并；评分时才按 `trial_id` 合并。候选容差仍为横向 3 mm、
垂深 1 mm、drop 54/15 px，单工位实验值。
