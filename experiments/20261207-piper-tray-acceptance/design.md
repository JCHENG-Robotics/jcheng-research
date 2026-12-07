# PiPER X 托盘工位：独立入槽验收离线验证器（设计）

> 状态：2026-12-07 预注册，离线执行。单工位、只读历史资料；不启动机器人、
> DDS、相机进程或运动。关联 [MVE-0](../20261207-hexashell/design.md)、
> [HexaShell 调研](../../reports/20261207-hexashell.md)。

## 1. 目标

在 PiPER X 固定托盘工位上，把“执行完成”与“独立观测确认入槽”分开：
验证器只读释放后的原始观测、标定版本和时间戳；评估器另读预先冻结的人工
裁决或独立测量。两者只在评分阶段按 `trial_id` 合并，验证器看不到参考标签。

优先复用：

- `jcheng-perception` `scripts/side_slot_check.py`（`7a496cf`）：侧视轮廓
  drop 与空槽参考比较，输出 0/24/44/68 px 四个历史状态；
- `jcheng-skills` `verification.verify_insertion@0.2.0`（`93bfea6`）：
  `depth` / `side_contour` 两种测量消费模式；
- 12-06 侧深原始帧的读取沿用操作侧 `side_depth.py`（`ckw_labpick`，本地
  只读；记录路径与哈希，不复制进仓库）。

`verify_insertion` 明确 `lateral_assessed: false`。因此本实验在验证器里加一条
**声明式横向门**（`|dy| <= 3 mm`，取自 `side_depth.compare` 的已声明判据），
并把“仅技能”和“技能 + 横向门”两种预测都记录下来。

## 2. 两路输入

### 2.1 验证器输入（`data/observations.jsonl`）

每个病例：

| 字段 | 含义 |
|---|---|
| `trial_id` | 试次 ID；验证器只按它分组 |
| `session_id` | 会话 |
| `group` | `linked_place` / `missing_observation` / `not_applicable` / `dev_calibration` / `invalid_observation` |
| `execution_status` | 执行状态；仅用于复算旧基线，不参与预测 |
| `observation_type` | `side_depth_series` / `side_contour_image` / `top_view_only` / `none` |
| `raw_paths` | 原始帧（相对 workspace） |
| `measurement_path` | 可选，已记录测量；只做一致性核对，不读 `seated` 字段 |
| `calibration_path` / `calibration_sha256` | 标定版本 |
| `capture_time_utc` / `capture_time_source` | 观测时间与来源 |
| `link_status` / `link_basis` | 是否能关联到该次放置 |
| `freshness` / `age_ms` / `max_age_ms` | 新鲜度 |
| `quality` | `frames`、`bottom_sigma_mm` 等 |
| `invalid_reason` | 仅 invalid 组 |

验证器不读取 `data/references.json`，也不读取任何 `seated` 布尔字段。

### 2.2 评估器输入（`data/references.json`）

每个 `trial_id` 的冻结标签：`seated` / `not_seated` / `unknown` /
`unassessable`，附来源、置信度和限制。来源只允许：

- 预先存在的人工裁决（证据 README、操作者目检、审计登记）；
- 与验证器测量独立的测量（例如另一视角/另一传感器）。

执行 `COMPLETED` 只用于复算旧基线，不作为标签。

## 3. 输出状态

验证器对每个可判病例输出：

- `seated`：技能判 seated，且横向门通过；
- `not_seated`：技能判 rim/empty/partial，或横向门失败；
- `unknown`：画面缺失、观测过期、无法关联试次、标定哈希不匹配、
  多观测冲突、质量不足。

验证器同时记录 `skill_verdict`、`skill_only_prediction`、`lateral_dy_mm`、
`lateral_ok`、`unknown_reasons` 和证据质量，便于区分“拒判”与“误判”。

## 4. 病例与分母

- **linked_place**：能关联到实际放置、且有释放后侧视观测的病例。
  当前只有 12-06 P03/P04 两例（原始深度 4 帧 + 标定 `seated_20261206.json`）。
- **missing_observation**：有实际放置但缺侧视观测的病例（12-01 P01/P03/P04、
  12-04、late-slot、12-05 live2）；验证器必须输出 `unknown`。
- **not_applicable**：未完成放置的 pick/拒绝/partial 病例，不进入分母。
- **dev_calibration**：12-05 的四个静态侧视帧，只用于校准/回归，不计入评估。
- **invalid_observation**：合成的缺失图像、过期、未关联、标定哈希不匹配和
  多观测冲突；只测试拒判路径，不作为物理样本。

正式评估目标保持不变：20 次确认坐实、20 次确认未坐实、10 次无效观测。
本轮若仍无独立坐实正例，`seated` 召回标为**不可估计**，结果登记
`inconclusive`。

## 5. 指标

| 指标 | 定义 |
|---|---|
| 假阳性 | 预测 seated、参考 not_seated |
| 真阴性 | 预测 not_seated、参考 not_seated |
| 拒判 | 预测 unknown；按缺失/过期/冲突原因分列 |
| 开发集一致 | 4 个静态帧的预测与已知状态一致 |
| 无效观测拒判 | 5 个 invalid 病例全部 unknown |
| 坐实召回 | 参考 seated 中预测 seated 的比例；无正例时不可估计 |
| 仅技能假阳性 | 不接横向门时 `verify_insertion` 的假阳性数 |

## 6. 失败与回退

- 验证器或评估器任一无法读取输入、标定哈希不匹配或出现未登记字段时，
  该病例记 `unknown`，不填值。
- 不修改 `jcheng-perception`、`jcheng-skills` 或 `jcheng-system`；仅在本
  实验目录写派生 JSON/JSONL。
- 整个实验可删除实验目录回退；历史证据与原始图像保持原位、只读。

## 7. 最小字段与契约候选

单工位结果用于确定最小字段：`trial_id`、`skill/version/binding`、观测来源
与原始引用哈希、`capture_time`/`clock_domain`、`calibration_id/hash`、
`frames`/`bottom_sigma_mm`、垂直特征与容差、横向 `dy` 与容差、
`lateral_assessed`、`verdict`、`unknown_reasons`。跨仓契约只在
`jcheng-interfaces` 的现有评审流程中提出候选，不在本实验改产品 schema。

## 8. 2026-12-07 round-2 amendment

本轮在上节基础上收紧了判定与评分：

1. **双轴判定**：垂直与横向都评估且都通过才 `seated`；任一轴有明确有效超差
   即 `not_seated`；一轴通过、另一轴未评估，或两轴都未评估，输出 `UNKNOWN`。
   硬门（画面、哈希数量/内容、标定、时钟、年龄、关联、冲突）先于轴判定。
2. **缺失年龄保持缺失**：不把 `age_ms` 回填成 100；缺失即 `UNKNOWN`
   （`observation_age_missing`）。原始文件与哈希逐项核对；数量不匹配直接
   拒绝（`raw_hash_count_mismatch`）。
3. **评分按唯一试次**：假阳性分母是独立确认负例（本轮 6），坐实召回分母是
   独立确认正例（本轮 0）；UNKNOWN 与可判率单列；分母 0 输出
   `not_estimable`。20/20/10 的到位状态按唯一试次、与性能判定分开。
4. **盲测导入**：冻结验证器/技能/标定/坐标方向/单位/候选容差（横向 3 mm
   沿用），观测与标签分文件，按 trial ID 仅在评分时合并；重复折叠、冲突
   拒绝。留出样本覆盖左右偏、阈值附近、垂直超差但横向对齐、独立确认坐实
   的真实放置；真实样本由现场负责人另行安排。
5. **回归**：P03/P04 保留为固定回归样本；静态 seated 帧因横向未评估从
   `seated` 变为 `UNKNOWN`，其技能 verdict 仍 `seated`，开发集匹配仍 4/4。

## 9. 2026-12-07 round-3 amendment

1. **分区**：`regression`（P03/P04）、`historical`（其余历史真实病例）、
   `blind_real`（正式盲测）、`blind_real_pilot`（先导）、`synthetic_branch` /
   `synthetic_invalid`、`dev_calibration`、`not_applicable` 分开计数。
2. **正式 20/20/10 只统计 `blind_real`**；按唯一 `trial_id` 计算。性能判定与
   样本到位分开：正式样本为 0 时性能 `not_evaluable`，到位 `not_met`，比率
   `not_estimable`，不写成 0%/100%。
3. **真实无效观测**：真实试次 + 缺失/过期/不可判/导入拒绝的记录保留 trial ID、
   证据、原因和标签（若有）；导入拒绝写入 `blind-rejected.jsonl`，评估器以
   `invalid_rejected` 计入 invalid，不从分母消失。重复试次只计一次；跨
   `regression`/`blind_real` 的同一试次 quarantine。
4. **采样包**：正式批次、先导批次、观测/标签模板、证据检查表、一条复跑命令；
   先导批用于调参/校准，不计入正式 20/20/10。
5. **测试**：补入正例后召回可计算；达到 20/20/10 后 readiness 翻转；分区隔离、
   拒绝保留、重复折叠、跨分区 quarantine 均有回归测试。
