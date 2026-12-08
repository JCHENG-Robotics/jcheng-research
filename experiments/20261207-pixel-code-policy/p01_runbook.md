# P01 首条真实正例 — 采集、同步、标注与单条验收 Runbook

- **状态**：**离线准备完成；会话授权未到位，未采集、未标注、未验收。**
- **对象**：`tray-128x86`，按 86 mm 方向夹持；计划槽位 `P01`，会话 `S-dev-01`（dev）。
- **主标签**：`lift_s + 1.0` 时同一物体是否仍在夹爪中（`held`）。
- **范围**：获授权后执行；未授权时不得开相机、DDS、设备或运动。
- **清单**：[batch1_checklist.md](batch1_checklist.md)；策略：[data/acceptance_policy.v1.json](data/acceptance_policy.v1.json)

> 本 runbook 是操作准备，不是授权。每次会话必须有单独的、写明的 per-session
> 授权（日期、操作者、范围、存储位置）；没有授权就停在准备阶段。

---

## 0. 授权与前置检查

- [ ] 授权记录已写入会话目录：日期、操作者、允许的动作、相机、存储位置。
- [ ] 工位清空，操作者在运动/相机路径外；不重启 vendor 容器；不把软件停止称为 e-stop。
- [ ] 会话 id `S-dev-01`；trial id `batch1-P01`；物体 id `tray-128x86`；夹持方向宽度实测 86 mm。
- [ ] 单一相机 owner；顶部 Gemini 335L 为主，腕部/侧视只作补充证据。
- [ ] 会话目录在授权存储位置，例如：
  ```text
  <authorized-root>/S-dev-01/
  ├── raw/                 # 原始连续录像，不进入公开仓库
  ├── calibration/         # 内参/外参、cell、TCP、夹爪单位与哈希
  ├── sync/sync_pairs.jsonl
  ├── labels/p01_label_sheet.csv
  ├── p01_manifest.json
  └── p01_acceptance.json
  ```

## 1. 录像

- [ ] 连续录制，从 `close − 0.5 s` 至少到 `decision + 2 s`（以便记录 decision 后滑移
      与落座）；建议整段 8–20 s。
- [ ] 30 fps；顶部视角必须能判断物体相对夹爪的去留；不剪辑失败瞬间。
- [ ] 记录 `close_s`、`lift_s`、`release_s` 的画面时间；`decision_s` 由
      `lift_s + 1.0` 计算，不单独凭命令时间填写。
- [ ] 保留原始文件并计算 `sha256`；`video_path` 用相对授权根，禁止绝对路径与 `..`。

## 2. 会话标定

- [ ] 相机内参/外参、cell/工位变换、TCP 与夹爪单位已记录。
- [ ] 生成 `calibration_id` 与 `calibration_sha256`；写入 manifest 的 session 与 trial。
- [ ] 标定变更后必须新开会话；不得把 2026-11-30 的旧包直接套到新会话。

## 3. 相机—总线同步（≥30 个不同相机帧）

- [ ] 采集 ≥30 个**不同原始相机帧**的配对时间戳；同一 `camera_ns` 重复出现只计一次，
      不同相机帧可以配到同一个总线样本（总线率低于相机率时允许）。方法必须写明
      （例如硬件触发、同一时钟源）。
- [ ] 保存为 JSONL（`{"camera_ns":..., "bus_ns":...}`）或 CSV（`camera_ns,bus_ns`）。
- [ ] 运行统计工具，得到 manifest 需要的 `block`：

```bash
python3 -I scripts/sync_stats.py \
  --pairs "<authorized-root>/S-dev-01/sync/sync_pairs.jsonl" \
  --method "<hardware-trigger|same-clock|...>" \
  --out "<authorized-root>/S-dev-01/sync/sync_stats.json"
```

- [ ] `accepted=true`，且 `samples ≥30`（不同相机帧；`duplicate_camera_rows` 不计入）、
      `p95_abs_ms ≤33.3`、`max_abs_ms ≤50.0`。
- [ ] 同一对时间戳重复 30 次只会得到 `samples=1`，必须判样本不足。
- [ ] 10 s 偏移、不同帧 <30、p95/max 超差 → **P01 不合格**，先解决同步问题。
- [ ] 只记录导入文件逐行差值（`imported_frame_state_skew_ms`）**不能**替代本节。

## 4. 两位独立标注者

- [ ] `L1` 与 `L2` 各自独立看片段；不看 B/C 输出、阈值或调参记录。
- [ ] 使用 [data/p01_label_sheet.csv](data/p01_label_sheet.csv) 或同字段表格；两人分别填。
- [ ] 主标签只看 `decision_s = lift_s + 1.0`：同一物体是否仍在夹爪中。
- [ ] decision 前/时滑移 → `slipped`；decision 后滑移 → `post_decision_slip_s`，主标签
      仍可为 `held`；落座结果单独填 `place_outcome`。
- [ ] 闭合后未离台：仍夹住 → `held` 观测样本（对主指标 `unresolvable`，不是负例）；
      空夹 → `lost-or-empty/empty_close`；无法判断 → `unresolvable`。
- [ ] 两人分歧 → `unresolvable` 并保留两份理由；不得取多数。
- [ ] 结果只用于评分器；标签清单不进入公开仓库。

## 5. 填写 P01 manifest

从 [data/p01_manifest.template.json](data/p01_manifest.template.json) 复制到授权目录，
替换所有 `TBD` 与占位数值；至少核对：

- `trial_id = batch1-P01`、`session_id = S-dev-01`、`object_id = tray-128x86`；
- `video_path` 相对授权根、`video_sha256` 为实际文件哈希；
- `window.close_s/lift_s/decision_s/release_s`；`decision_s == lift_s + 1.0`；
- `time_quality.camera_bus_sync` 使用第 3 步的 `block`；
- `calibration_id` 等于 session 的版本；
- `label=held`、`label_source=independent`、`labeler=L1`、`label_evidence` 写明
  侧视或 `L2` 复核；
- `negative_kind=null`、`place_outcome` 按实际填写、`rejections` 按实际填写。

## 6. 单条验收（省略 `--gate`）

```bash
python3 -I scripts/validate_labels.py \
  --manifest "<authorized-root>/S-dev-01/p01_manifest.json" \
  --root "<authorized-root>/S-dev-01" \
  --check-files --details \
  --out "<authorized-root>/S-dev-01/p01_acceptance.json"
```

检查：

- [ ] `counts = {"trials":1,"qualified":1,"unresolvable":0,"missing_label":0,"rejected":0}`
- [ ] `fatal = []`
- [ ] `time_quality.camera_bus_sync_measured == 1`，missing/out-of-tolerance/samples<30 均为 0
- [ ] `trials[0].status == "qualified"`，`label == "held"`，`reasons == []`
- [ ] `gate == null`（单条验收不套 feasibility/confirmation）
- [ ] 报告留在授权目录，不提交原始片段或标签到公开仓库。

## 7. 结果处理

**P01 合格**：计为冻结首批计划的第 1 个合格正例。计划槽位不变；合格计数来自
manifest/验收报告，不靠改计划。继续按同一流程采集其余 9 正 + 10 负。

**P01 失败**：按 `counts`/`reasons` 记录具体缺项（标签、同步、标定、窗口、哈希、
重复、decision 等）；先解决该问题再继续收样，不把 P01 计入批次，也不降低门槛。

**落座失败**：`place_outcome=not_seated` 不改变 `held`；P01 仍可合格。`full_run12`
没有独立留持标签，继续只作落座误报案例。

## 8. 批次启动条件

首批 10 正 + 10 负全部 `qualified`（dev/val），且 5 类拒绝分支、同步、标定、去重
全部通过后，才运行 `--gate feasibility`；通过后才启动 B 的离线回放。B 仍未接运行时。
