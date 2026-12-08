# 首批 10 正 + 10 负 — 采集与复核清单（v2，冻结）

- **计划**：[data/batch1_plan.v2.json](data/batch1_plan.v2.json)
- **策略**：[data/acceptance_policy.v1.json](data/acceptance_policy.v1.json)
- **验收入口**：[scripts/validate_labels.py](scripts/validate_labels.py) + [data/label_manifest.v2.schema.json](data/label_manifest.v2.schema.json)
- **v1 快照**：[data/batch1_plan.json](data/batch1_plan.json)、[data/batch1_plan_check.json](data/batch1_plan_check.json)、[data/label_manifest.schema.json](data/label_manifest.schema.json)、[data/label_acceptance.selftest.json](data/label_acceptance.selftest.json)、[scripts/validate_labels_v1.py](scripts/validate_labels_v1.py)
- **P01**：[p01_runbook.md](p01_runbook.md) · [scripts/sync_stats.py](scripts/sync_stats.py) · [data/p01_manifest.template.json](data/p01_manifest.template.json) · [data/p01_label_sheet.csv](data/p01_label_sheet.csv)
- **状态**：v2 计划已冻结；**未采集、未标注、未回放**
- **授权**：仅限离线准备。本清单不授权相机、DDS、设备、运动或实机采集；采集需单独的 per-session 授权。

---

## 1. 冻结内容

| 项 | 值 |
|---|---|
| 批次 | `batch1-20261207-v2`（supersedes v1） |
| 正例 | 10（托盘 `tray-128x86` 与盒子 `box-86x128` 各 5，按 86 mm 方向夹持） |
| 负例 | 10（滑移 4、空夹/空抓 6） |
| 观测样本 | 2 个“闭合后未离台”样本，**不计入 10+10，也不默认算负例** |
| 会话 | 2（`S-dev-01` dev、`S-val-01` val）；**不得使用最终留出集** |
| 复核 | 20 个槽位中 4 个（20%）由第二标注者独立复核 |
| 拒绝分支 | 5 个样本（遮挡/陈旧/乱序/错目标/丢帧各 1），不计入 10+10 |
| 主判定 | `lift_s + 1.0 s`：同一物体是否仍被夹持 |
| 时间门禁 | `camera_bus_sync`：≥30 个不同相机帧，同帧重复只计一次；p95 ≤33.3 ms，max ≤50.0 ms |
| 重复规则 | 同一 `video_sha256` + 重叠观察窗口 = 同一物理试次，只计一次 |
| 计划哈希 | 见 [SHA256SUMS](SHA256SUMS)；改动计划即失效 |

槽位 ID `P01–P10`（正）与 `N01–N10`（负）不得改号；v1 的 `N09/N10`（`not_lifted` 负例）已在 v2 中改为 `empty_close`，因为“未离台”本身不是留持负例。

## 2. 采集前

- [ ] 单独的 per-session 授权已记录；工位清空，操作者在运动路径外。
- [ ] 会话 ID 已分配（`S-dev-01` / `S-val-01`）；同一会话不得跨 dev/val。
- [ ] 物体 id 与夹持方向宽度实测并写入槽位；托盘与盒子各至少 5 次。
- [ ] 相机内参/外参、cell/工位变换、TCP 与夹爪单位已记录；给出 `calibration_id` 与
      标定文件 `sha256`，在本会话内冻结。
- [ ] **相机—总线同步**：按会话记录 ≥30 个不同原始相机帧的配对时间戳（同一
      `camera_ns` 重复只计一次；不同帧可配同一总线样本），统计 `median_abs_ms`、
      `p95_abs_ms`、`max_abs_ms` 与配对方法；仅记录导入文件逐行差值不算同步。
- [ ] 录制存储位置在授权目录；原始视频不进入公开仓库。
- [ ] 相机单一 owner；不启动第二个采集进程。

## 3. 每个槽位

- [ ] 连续片段覆盖 `close − 0.5 s` 到 `decision_s`（`lift + 1.0 s`）；空夹覆盖
      `close − 0.5 s` 到 `close + 1.0 s`；不剪辑失败瞬间。
- [ ] 记录 `close_s`、`lift_s`、`decision_s`、`release_s`、`slip_s`、
      `post_decision_slip_s`、`clip_duration_s`；事件时间由画面标注者给出。
- [ ] 顶部视角能判断物体相对夹爪的去留；侧视/腕部只作补充证据，不能替代标签。
- [ ] 长录像切多个试次时，每个试次的 `[close − 0.5, decision]` 窗口必须可追溯且
      **互不重叠**；同一视频哈希的重叠行按重复物理试次处理。
- [ ] 失败片段保留：滑移、空夹、未离台、碰撞、遮挡、丢帧都不得静默丢弃。

## 4. 主指标与标签

**主判定固定为 `lift_s + 1.0`**：此刻同一物体是否仍由夹爪夹持。`decision_s` 必须
等于 `lift_s + 1.0`（空夹为 `close_s + 1.0`）。

- **之后**发生的滑移写入 `post_decision_slip_s`，不改变主标签；评分为“held +
  后段滑移”，单独统计。
- 落座结果写入 `place_outcome`，同样不改变主标签。
- 闭合后未离台：按可观察的物理状态标注。物体仍在夹爪内 → `held`，但因没有
  `lift_s`，对“lift+1.0 主指标”记 `unresolvable`（观测样本，不是正例也不是负例）；
  空夹 → `lost-or-empty/empty_close`，可计负例；无法判断 → `unresolvable`。
  **单凭“未离台”不能归为留持负例。**

| 标签 | 判据 | 不算 |
|---|---|---|
| `held` | 在 `decision_s` 仍夹持同一物体；落座失败不影响 | 夹爪闭合但物体不在；decision 前已滑脱 |
| `slipped` | decision 时或之前物体相对夹爪可见位移并脱出 | decision 之后的滑移（记 `post_decision_slip_s`，主标签仍可为 held） |
| `lost-or-empty` | decision 时物体已不在夹爪内（空夹/提前掉落） | 仅因未离台；仅因落座失败 |
| `unresolvable` | 遮挡、帧不足、时间不可对齐、身份冲突、复核分歧、无 lift 的 held 观测 | 用“看起来像”强行判 held/slipped |

`full_run12`（2026-12-06，闭合 55.7 mm、lift `COMPLETED`、落座未成）缺少独立留持
标签，继续只作为**落座误报案例**，不进入标签清单。

## 5. 落座失败如何另记

`place_outcome ∈ {seated, not_seated, not_attempted, unknown}` 与留持标签**分开**：

- 物体仍在夹爪内、但没落进槽 → `label=held`，`place_outcome=not_seated`；**不计负例**。
- 物体在 decision 前离开夹爪 → `label=slipped` / `lost-or-empty`，可同时记
  `place_outcome=not_seated`。
- 物体在 decision 后滑出 → `label=held`，`post_decision_slip_s` 记录，落座另记。

## 6. 复核

- 标注者只拿片段、槽位、事件候选与物体 id；**不看 B/C 输出、阈值或调参记录**。
- 每个槽位记录 `label`、`label_confidence`、`label_evidence`（侧视录像或双复核）、
  `labeler`；标签来源必须是 `independent`。
- 4 个槽位（P01、P06、N01、N06）由 `L2` 独立复核；分歧记 `unresolvable` 并保留两份理由。
- 标签清单在评分前冻结，标签不进公开仓库；仓库只收聚合计数。

## 7. 拒绝类与时间质量

| 类别 | 记录 | 处理 |
|---|---|---|
| 遮挡 | `occlusion` 起止 | 处理后仍无法确认 → `unresolvable` |
| 陈旧 | `stale` | 不得确认 `HELD` |
| 乱序 | `out_of_order` | 不得确认 `HELD` |
| 错目标 | `wrong_target` | 不得跨身份关联 |
| 丢帧 | `dropped_frames` | 缺口不足以确认 → `unresolvable` |

**时间验收**（[data/acceptance_policy.v1.json](data/acceptance_policy.v1.json)）：

- 统计口径：每会话 ≥30 个**不同相机帧**（同一 `camera_ns` 重复只计一次；不同帧
  可共享一个总线样本），报 `samples`、`median_abs_ms`、
  `p95_abs_ms`、`max_abs_ms`。
- 阈值：**p95 ≤33.3 ms**（当前 30 fps 一帧）且 **max ≤50.0 ms**（当前约 20 Hz
  总线一个采样）；依据是当前观测链，不是通用设备常数。
- 未测、样本 <30、p95/max 超差 → `unresolvable`，**在进入分母前剔除**。
- 10 s 同步差明确判不合格；`imported_frame_state_skew_ms` 单独记录，不能替代。

## 8. 验收入口

```bash
python3 -I scripts/validate_labels.py \
  --manifest "$LABEL_MANIFEST" --root "$DATA_ROOT" --check-files \
  --gate feasibility --out data/label_acceptance.v2.json
```

- **可行性只计 dev/val**；全 holdout 的 10+10 不能通过可行性。
- **确认只计 holdout**；dev/val 的 30+60 不能替代。
- 同一 `video_sha256` + 重叠窗口的不同 `trial_id`：只保留优先级最高的一行
  （qualified > unresolvable > missing_label），其余记 `duplicate_physical_trial`。
- 非重叠窗口的长录像切片允许，两段都可计数。

通过条件：**10 个合格正例 + 10 个合格负例**，≥2 个会话，滑移 ≥2、空夹 ≥2，
视频哈希与文件一致，`camera_bus_sync` 已测且在阈值内。

## 9. 延迟与误确认（B/C 评分时）

原版 [design.md](design.md) 的门槛，不在标签验收阶段测：

- 目标为 5 Hz 候选处理时，端到端软件 **p95 ≤100 ms、p99 ≤200 ms**；同时报 p50/p95/p99，
  同主机、同图像、同处理条件；采集时效用观测链本地预算。
- C 对负例**零误确认**、正例确认率 ≥90%，并在 +10 个百分点或 −100 ms 中至少满足一项
  （后者要求正例确认率下降 ≤5 个百分点）。
- 所有注入的陈旧、失配、不可见窗口不得确认 `HELD`；拒绝分支不得放行。
- 60 个独立负例、零误确认时，单侧 95% 上界约 4.9%；按 session 分层报告区间。

## 10. 何时可以启动 B 的真实回放

以下全部满足后，才在冻结的可行性集上跑 B：

1. 10 正 + 10 负全部 `qualified`，且覆盖 dev/val ≥2 个会话；
2. 视频哈希、标定版本、观察窗口通过 `validate_labels.py --check-files`；
3. `camera_bus_sync` 按 §7 统计并通过 p95/max 阈值；
4. 同一物理试次无重复计数，长录像切片窗口互不重叠；
5. 5 类拒绝分支已验证；
6. 标签清单与哈希冻结，标签未泄漏给 B/C；
7. 单独的评分授权与运行记录就绪（仍为离线，不接运行时）。

B 的可行性回放之后，才允许在开发示教上生成一版 C。
