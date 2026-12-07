# 采集与独立标注要求 — 留持试次

- **日期**：2026-12-07
- **状态**：要求（供下一轮采集/标注评审）；本轮未采集、未标注
- **适用**：PiPER X 固定工位，顶部 Gemini 335L 为主视角，腕部/侧视为可选
- **设计门禁**：[design.md](design.md)（原版）与 [design_alignment.md](design_alignment.md)；当前缺口：[data_audit.md](data_audit.md) §6
- **机器验收入口**：[data/label_manifest.schema.json](data/label_manifest.schema.json) · [scripts/validate_labels.py](scripts/validate_labels.py)
- **首批清单**：[batch1_checklist.md](batch1_checklist.md) · [data/batch1_plan.json](data/batch1_plan.json)

---

## 1. 试次定义

**一次抓取 = 一个试次。** 从夹爪张开接近物体开始，到闭合、抬起、搬运、释放（或
确认脱出）结束。同一物体的重复抓取各算一个试次；同一试次内的重试不另计，需在
`notes` 记录。

每个试次必须有：

| 字段 | 要求 |
|---|---|
| `trial_id` | 稳定唯一，例如 `rg3-20261215-t004`；重复即拒绝 |
| `session_id` | 录制会话 id；同一会话不得跨开发/验证/留出 |
| `object_id` | 试次级物体 id（例如 `tray-128x86-a`、`box-86x128-b`） |
| `object_width_mm` | 夹持方向上的实测宽度；用于 A 区间与合理性检查 |
| `video_path` | 相对授权数据根；禁止绝对路径与 `..` |
| `video_sha256` | 原始片段哈希；片段本身留在授权位置，不进 git |
| `frames` / `fps` | 帧数与帧率 |
| `window.close_s` | 闭合事件时间（相对片段起点） |
| `window.lift_s` | 抬起开始时间；空夹为 `null` |
| `window.release_s` | 释放或确认脱出时间 |
| `window.slip_s` | 首次可见滑移时间；`slipped` 必填，`held` 必须为 `null` |
| `window.clip_duration_s` | 片段总长；用于检查前 0.5 s / 后 1.0 s 覆盖 |
| `time_quality.imported_frame_state_skew_ms` | 导入文件逐行时间戳差；`0.0` 只是文件属性，不是同步证据 |
| `time_quality.camera_bus_sync` | 相机—总线同步：`status`、`method`、`value_ms`；`missing` 即时间对齐缺失 |
| `calibration_id` | 该会话绑定的相机 + cell + TCP 标定版本；必须等于 session 的版本 |
| `label` | `held / slipped / lost-or-empty / unresolvable`；`null` 记缺标签 |
| `negative_kind` | 负例细分：`slip / empty_close / not_lifted / other`；正例为 `null` |
| `label_confidence` | 0–1 |
| `label_source` | 必须是 `independent` |
| `labeler` / `label_evidence` | 标注者代号；侧视录像或双复核的参考证据 |
| `place_outcome` | `seated / not_seated / not_attempted / unknown`；与留持分开 |
| `rejections` | 遮挡/陈旧/乱序/错目标/丢帧的起止时间、`handled` 与原因 |

## 2. 画面要求

1. **连续**：闭合前 ≥ 0.5 s 到抬起后 ≥ 1.0 s；建议整段 8–20 s。
2. **可见**：顶部视角必须能看见物体相对夹爪的去留；托盘/盒子被夹爪遮挡的部分，
   用腕部或侧视补足，但**不得**用另一个视角的检测结果直接替代标签。
3. **不剪辑**：片段不得裁掉失败瞬间；允许无损封装，不允许重编码后丢失时间戳。
4. **时间戳**：帧时间戳、总线测量时间戳、事件时间三者都要保留；事件时间由标注者
   从画面标出，不用控制命令时间冒充。
5. **标定**：每个会话开始前记录相机内参/外参、cell/工位变换、TCP 与夹爪单位；
   标定文件哈希写入清单。标定变更后必须新开会话。
6. **参考证据**：原版设计要求独立侧视录像**或**两位复核者；两者至少满足一项。
   侧视只用于判“物体是否仍在夹爪内”，不用于横向身份/位姿。
7. **时间质量**：`camera_bus_sync` 必须是实测（方法 + 数值）；只记录导入文件的
   逐行时间戳差不算同步。缺失同步记 `unresolvable`，不得用 `0.0 ms` 代替。

## 3. 标签定义与判读

| 标签 | 判据 | 不算 |
|---|---|---|
| `held` | 抬起后物体仍由夹爪夹持；允许后续落座失败 | 夹爪闭合但物体不在（空夹）；单帧看到物体但随后脱出 |
| `slipped` | 搬运中物体相对夹爪可见位移，随后脱出或明显失位 | 物体在落座时被推走但全程在夹爪内（记 `held` + place 失败） |
| `lost-or-empty` | 闭合时未夹到物体，或抬起前已掉落 | 遮挡导致看不见（`unresolvable`） |
| `unresolvable` | 遮挡、帧不足、时间不可对齐、身份冲突、标注者分歧 | 不允许用“看起来像”强行判 held/slipped |

补充规则：

- `held` 不等于任务成功；`slipped` 不等于整个任务失败。两者分开记录。
- 落座失败（`seated=false`）不自动等于 `slipped`；必须先看物体是否仍在夹爪内。
- 夹爪闭合行程只在 A 中使用；不得作为 B/C 的标签或输入。
- 同一试次出现两种解释时记 `unresolvable` 并写明冲突，不取多数。

## 4. 负例分层

确认试验的 60 个负例至少覆盖：

| 类型 | 建议最少 | 说明 |
|---|---|---|
| 抬起中滑移 | 20 | 物体相对夹爪位移后脱出 |
| 空夹/未夹到 | 20 | 闭合平台接近空夹，抬起前后无物体 |
| 闭合后未离台 | 10 | 夹住但未抬起，或抬起前掉落 |
| 其他失败 | 10 | 碰撞、遮挡后的实际脱出等 |

可行性筛查的 10 个负例至少要覆盖前两类各 2 个。正例 10 个应覆盖至少 2 种物体
（例如托盘与空盒），避免单一物体过拟合。

## 5. 独立标注流程

1. 标注者只拿到片段、事件候选和物体 id；**不**拿到 B/C 输出、阈值或调参记录。
2. 标注者在片段上标 `close_s`、`lift_s`、首次滑移/脱出 `slip_s`、`release_s`，
   再给标签、置信度与参考证据（侧视录像或双复核）。
3. 第二标注者对 ≥20% 试次复核；分歧记 `unresolvable` 并保留两份理由。
4. 标签写成 JSON 清单（schema：[data/label_manifest.schema.json](data/label_manifest.schema.json)），
   与视频哈希一起冻结；评分器只读清单。
5. 标签清单留在授权位置，**不进入公开仓库**；仓库只放 schema、校验器和聚合统计。
   评分前标签不得泄漏给 B/C；`validate_labels.py` 默认只输出聚合计数。

## 6. 切分与冻结

- 按**录制会话**切分：`dev` / `val` / `holdout`；同一会话的所有试次只进一个切分。
- 开发示教用于 C 的特征/结构选择；验证集用于选一版 C；最终留出集只用于评分。
- 回放前冻结：
  - 清单文件哈希（trial id、视频哈希、标签文件哈希、切分）；
  - B/C 代码 commit、依赖版本、运行命令；
  - 评分脚本哈希与阈值。
- 冻结后不得改标签、切分或阈值；任何改动需新开一轮并记录原因。

## 7. 门槛算术

```text
可行性筛查： positives >= 10 且 negatives >= 10
确认试验：   positives >= 30 且 negatives >= 60（按 §4 分层）
```

负例按 `slipped` + `lost-or-empty` 合计；`unresolvable` 不计入任何一类，单独报告。
遮挡/陈旧/乱序/错目标/丢帧是**拒绝类**，不是负例。

机器验收：

```bash
python3 -I scripts/validate_labels.py \
  --manifest "$LABEL_MANIFEST" --root "$DATA_ROOT" --check-files \
  --gate feasibility --out data/label_acceptance.json
```

- `counts.qualified`：结构、哈希、标定、窗口、时间同步全部通过；
- `counts.unresolvable`：`unresolvable` 标签、`camera_bus_sync=missing`、窗口不足、
  未处理拒绝；
- `counts.missing_label`：`label=null`、非独立来源、缺标注者/置信度/证据；
- `counts.rejected`：重复 `trial_id`、缺 ID/物体/会话、坏哈希、标定不匹配、窗口
  自相矛盾；重复记录全部拒绝，不取第一条。
- `gate.passed` 只在合格正例 ≥10、合格负例 ≥10、会话 ≥2、滑移 ≥2、
  空夹/未离台 ≥2 时为真。

## 8. A 的物体专属区间

对每个物体族，至少采集：

- 5 次空夹闭合（记录平台毫米）；
- 5 次正确夹持（记录平台毫米）；
- 5 次已知滑移/脱出（记录闭合平台与脱出时间）。

A 的接受带取“正确夹持平台 ± 实测离散”，并与空夹平台分开；**不得**沿用托盘的
54.0–59.5 mm 到其他物体。本轮审计的 51 集演示平台为 35.0–42.6 mm（物件不同），
只能说明区间是物体专属，不能作为任何新物体的 A 带。

## 9. 存储与合规

- 原始视频/私有数据留在授权位置（Orin 或本机授权目录）；不进入 git。
- 仓库只放：清单、哈希、聚合计数、脱敏日志、结论。
- 不记录密钥、token、个人数据、内网地址或可识别的人员信息。
- 任何新采集/实机动作需单独的 per-session 授权；本文件不构成授权。
