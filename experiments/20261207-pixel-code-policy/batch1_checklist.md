# 首批 10 正 + 10 负 — 采集与复核清单（冻结）

- **计划**：[data/batch1_plan.json](data/batch1_plan.json)（20 个槽位；checker 见 [logs/batch1_plan_check.log](logs/batch1_plan_check.log)）
- **验收入口**：[scripts/validate_labels.py](scripts/validate_labels.py) + [data/label_manifest.schema.json](data/label_manifest.schema.json)
- **状态**：计划已冻结；**未采集、未标注、未回放**
- **授权**：仅限离线准备。本清单不授权相机、DDS、设备、运动或实机采集；采集需单独的 per-session 授权。

---

## 1. 冻结内容

| 项 | 值 |
|---|---|
| 批次 | `batch1-20261207` |
| 正例 | 10（托盘 `tray-128x86` 与盒子 `box-86x128` 各 5，按 86 mm 方向夹持） |
| 负例 | 10（滑移 4、空夹 4、闭合后未离台 2） |
| 会话 | 2（`S-dev-01` dev、`S-val-01` val）；**不得使用最终留出集** |
| 复核 | 20 个槽位中 4 个（20%）由第二标注者独立复核 |
| 拒绝分支 | 5 个样本（遮挡/陈旧/乱序/错目标/丢帧各 1），不计入 10+10 |
| 判定窗口 | `[close − 0.5 s, max(lift + 1.0 s, release)]`；主判定点 `lift + 1.0 s` |
| 落座 | 单独记 `place_outcome`，不改变留持标签 |
| 计划哈希 | 见 [SHA256SUMS](SHA256SUMS)；改动计划即失效 |

槽位分配见计划 JSON；槽位 ID `P01–P10`（正）与 `N01–N10`（负）在采集前不得改号。

## 2. 采集前

- [ ] 单独的 per-session 授权已记录；工位清空，操作者在运动路径外。
- [ ] 会话 ID 已分配（`S-dev-01` / `S-val-01`）；同一会话不得跨 dev/val。
- [ ] 物体 id 与夹持方向宽度实测并写入槽位；托盘与盒子各至少 5 次。
- [ ] 相机内参/外参、cell/工位变换、TCP 与夹爪单位已记录；给出 `calibration_id` 与
      标定文件 `sha256`，在本会话内冻结。
- [ ] 时钟：记录相机—总线同步的测量方法与数值（`camera_bus_sync`）。仅记录导入文件
      内部的逐行时间戳差（`imported_frame_state_skew_ms`）**不算**同步证据。
- [ ] 录制存储位置在授权目录；原始视频不进入公开仓库。
- [ ] 相机单一 owner；不启动第二个采集进程。

## 3. 每个槽位

- [ ] 连续片段覆盖 `close − 0.5 s` 到 `lift + 1.0 s` 之后；空夹覆盖 `close − 0.5 s`
      到 `close + 1.0 s`；不剪辑失败瞬间。
- [ ] 记录 `close_s`、`lift_s`、`release_s`、`slip_s`（若发生）与 `clip_duration_s`；
      事件时间由画面标注者给出，不用控制命令时间冒充。
- [ ] 顶部视角能判断物体相对夹爪的去留；侧视/腕部只作补充证据，不能替代标签。
- [ ] 失败片段保留：滑移、空夹、未离台、碰撞、遮挡、丢帧都不得静默丢弃。
- [ ] 写 `notes`：异常、操作者干预、与相邻槽位的关系。

## 4. 留持窗口与判定

**标准窗口**：`[close_s − 0.5, max(lift_s + 1.0, release_s)]`，主判定点
`lift_s + 1.0`。窗口内必须能连续看到物体相对夹爪的位置；窗口不足记
`unresolvable`，不得用相邻帧补分母。

| 标签 | 判据 | 不算 |
|---|---|---|
| `held` | 抬起后物体仍由夹爪夹持；落座失败不影响 | 夹爪闭合但物体不在；单帧看到但随后脱出 |
| `slipped` | 搬运中物体相对夹爪可见位移并最终脱出 | 只在落座时被推走、但全程在夹爪内 |
| `lost-or-empty` | 闭合时未夹到，或抬起前已掉落 | 遮挡导致看不见（`unresolvable`） |
| `unresolvable` | 遮挡、帧不足、时间不可对齐、身份冲突、复核分歧 | 用“看起来像”强行判 held/slipped |

空夹没有 `lift_s`：窗口为 `[close_s − 0.5, close_s + 1.0]`，`lift_s = null`。
`slip_s` 必须落在 `[lift_s, release_s]`；`held` 不得有 `slip_s`。

## 5. 落座失败如何另记

`place_outcome ∈ {seated, not_seated, not_attempted, unknown}` 与留持标签**分开**：

- 物体仍在夹爪内、但没落进槽 → `label=held`，`place_outcome=not_seated`；**不计负例**。
- 物体在落座阶段离开夹爪 → 结合 `slip_s` 记 `slipped`，同时可记 `place_outcome=not_seated`。
- 2026-12-06 `full_run12` 是前者：闭合 55.7 mm 被 A 接受、抬起 `COMPLETED`、侧视
  校正始终未落座；该试次只能作为“held + place 失败”的候选，不是 `slipped`，也没有
  独立标签。

## 6. 复核

- 标注者只拿片段、槽位、事件候选与物体 id；**不看 B/C 输出、阈值或调参记录**。
- 每个槽位记录 `label`、`label_confidence`、`label_evidence`（侧视录像或双复核）、
  `labeler`；标签来源必须是 `independent`。
- 4 个槽位（P01、P06、N01、N06）由 `L2` 独立复核；分歧记 `unresolvable` 并保留两份理由。
- 复核完成后再生成标签清单；清单在评分前冻结，标签不进公开仓库。

## 7. 拒绝类与时间质量

| 类别 | 记录 | 处理 |
|---|---|---|
| 遮挡 | `occlusion` 起止 | 处理后仍无法确认 → `unresolvable` |
| 陈旧 | `stale` | 不得确认 `HELD` |
| 乱序 | `out_of_order` | 不得确认 `HELD` |
| 错目标 | `wrong_target` | 不得跨身份关联 |
| 丢帧 | `dropped_frames` | 缺口不足以确认 → `unresolvable` |

`rejections[].handled=false` 的试次不进入合格计数。`camera_bus_sync.status=missing`
记 `unresolvable`（时间对齐缺失），不得用 `imported_frame_state_skew_ms=0.0` 代替。

## 8. 验收入口

```bash
python3 -I scripts/validate_labels.py \
  --manifest "$LABEL_MANIFEST" --root "$DATA_ROOT" --check-files \
  --gate feasibility --out data/label_acceptance.json
```

- 合格：`held / slipped / lost-or-empty`，结构、哈希、标定、窗口、时间同步全部通过；
- 无法判定：`unresolvable` 标签、时间同步缺失、窗口不足、未处理拒绝；
- 缺标签：`label=null`、非独立来源、缺复核者/置信度/证据；
- 拒绝：重复 `trial_id`、缺 ID/物体/会话、坏哈希、标定不匹配、窗口自相矛盾。

通过条件：**10 个合格正例 + 10 个合格负例**，≥2 个会话，滑移 ≥2、空夹/未离台 ≥2，
视频哈希与文件一致，`camera_bus_sync` 已测。未通过则不得启动 B 的真实回放。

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

1. 10 正 + 10 负全部为 `qualified`，且 ≥2 个录制会话；
2. 每个试次的视频哈希、标定版本、观察窗口通过 `validate_labels.py --check-files`；
3. `camera_bus_sync` 已测；导入文件逐行差值单独记录；
4. 拒绝类样本（遮挡/陈旧/乱序/错目标/丢帧）已单独验证；
5. 标签清单与哈希已冻结，标签未泄漏给 B/C；
6. 单独的评分授权与运行记录已就绪（仍为离线，不接运行时）。

B 的可行性回放之后，才允许在开发示教上生成一版 C；C 仍只能用与 B 相同的输入。
