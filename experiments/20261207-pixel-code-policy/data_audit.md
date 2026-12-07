# 数据审计 — PiPER X 留持试次与标签可用性

- **日期**：2026-12-07
- **状态**：**数据门禁未通过**。可计分试次 0（正例 0 / 负例 0）；真实配对回放未执行。
- **范围**：只读。未开相机、未连 DDS、未访问串口、未运动。
- **设计**：[design.md](design.md)
- **机器可读审计**：[data/audit.json](data/audit.json)；运行记录：[logs/audit_run.log](logs/audit_run.log)
- **审计脚本**：[scripts/audit_data.py](scripts/audit_data.py)

---

## 1. 方法

1. 在本机枚举所有 PiPER 录像/状态根：`jcheng-learning` 原生数据集、`servo_session`
   会话、`jcheng-system` 的 `deploy/piper-cell/evidence`。
2. 通过只读 SSH 盘点 Orin 上的 PiPER LeRobot 数据集、训练副本与纯关节记录；只列
   目录与元数据，不复制原始视频。
3. 对 51 集原生数据集逐集核对：帧数、两路图像数、实测状态行数、时间戳单调性、
   帧内状态与总线测量的一致性、夹爪闭合平台/行程、抬起代理、标签字段。
4. 对证据目录扫描 JSON 中类似标签的键（`outcome`、`seated`、`insert_ok` 等），
   只记录键名和计数，不复制内容。
5. 以“单次抓取 = 一个试次”统计；没有独立标签的试次只计入 `unresolvable`。

命令见 [README.md](README.md) §5；脚本只读，输出路径由 `--out` 指定。

## 2. 录制组与试次

| 组 | 位置/来源 | 录制组 | 试次（抓取） | 独立标签 | 说明 |
|---|---|---|---|---|---|
| RG-1 | 2026-11-29 own-real（Orin 源 + 本机原生导出 + 训练副本） | 1 | 51 | 0 | 30 fps，顶部 + 左腕，实测状态；训练副本与导出重复，不另计 |
| RG-2 | 2026-11-30 own-real（Orin 源 + 训练副本） | 1 | 2 录制 / 1 可用 | 0 | `studio_edits.json` 将 ep1 标为 `excluded`；可用 1 集 1,854 帧 |
| RG-3 | 2026-12-01 受监督 pick/place + tray retry | 2 会话 | 4 | 0 | 只有静态图与命令日志；无连续在手序列 |
| RG-4 | 2026-12-04…06 servo place-side | ≥3 次 place 会话 | 未按抓取分级 | 0 | 只有单帧/静态图与 place 级 `seated`/`insert_ok` |
| RG-5 | JCR-MMR-002 / AR5 语料 | 1 | 978 集（AR5） | 0 | 不同机体；不在本实验范围 |
| RG-6 | 纯关节记录（`merch_ep50_return.json`、`captures/*.jsonl`） | — | 0 | 0 | 无图像、无在手观测 |

**合计（PiPER）**：录制 57 次抓取；**52 次具备连续帧 + 实测状态**（RG-1 51 + RG-2 1），
4 次只有静态图与日志（RG-3），1 次被 `studio_edits` 排除；**独立标注 0 次**。

**试次状态汇总**：

| 状态 | 标注数 | 候选（未标注） | 说明 |
|---|---|---|---|
| `held` | 0 | 1 | 2026-12-01 `after_lift.png` 单张静态图；无连续窗口、无独立标签 |
| `slipped` | 0 | 2 | tray retry 的口头/文档记录：retry 1 “place 1 slid the tray out”；retry 2 未落座；无滑移时刻的连续画面 |
| `lost-or-empty` | 0 | 0 | 51 集演示的夹爪平台均 ≥ 35.0 mm，未发现空夹闭合候选 |
| `unresolvable` | **56** | — | 52 集 own-real + 4 次 system 抓取；缺身份、在手窗口、标定绑定或独立标签 |

> 候选不是标签。它们不能进入 B/C 评分；只用于说明“现有材料能支持什么”。

## 3. 逐项核对

### 3.1 RG-1（2026-11-29，51 集）

| 项 | 结果 |
|---|---|
| 集数 / 帧数 | 51 / **25,541** 帧（原生导出）；Orin 源 LeRobot 为 51 / **26,127** 帧 |
| 帧数差异 | 586 帧（2.24%）；provenance 记录 `dedup_images: true`，属导入去重，不是丢集 |
| 相机 | `top` + `left_wrist`，均为 640×480 RGB |
| 计数一致性 | 每集 `meta.frames` = frames.jsonl 行 = measurements.jsonl 行 = 两路 PNG 数，**51/51 一致** |
| 时间戳 | 51/51 严格单调；帧图像时间戳与测量时间戳逐行偏差 **0.0 ms** |
| 状态一致性 | 帧内 `observation.state` 与总线 `positions_rad` 最大绝对差 **0.0** |
| 状态真值 | `truth: measured`，`truth_source: bus_read` |
| 夹爪闭合 | 51/51 检出闭合平台；平台 **35.0–42.6 mm**（中位 37.8）；闭合行程 **21.0–53.9 mm**（中位 35.8） |
| 抬起代理 | 51/51 在闭合后 3 s 内 j2 变化 ≥ 0.10 rad |
| 空夹候选 | 0/51（平台均 ≥ 35.0 mm） |
| 标签 | `outcome: unknown` 51/51；`labels: []` 51/51 |
| 物体身份 | 仅任务名“商品整理”；无试次级 object id/tag |
| 相机标定 | provenance 只有 6 个 `joint_range_m100_100` + 1 个 `gripper_range_0_100`；**无相机内参/外参、无 cell 变换** |
| 标定绑定 | 数据集创建于 2026-11-29，早于 2026-11-30 的相机标定包；provenance 未绑定 |
| 数据质量报告 | 53 项检查，0 error / 0 warning / 5 skipped / 0 inconclusive，`result: pass`，`usable_for_training: true` |
| 数据集指纹 | `sha256:262318c9…`（quality 报告 root hash） |
| 导入来源 | `import-own-real-lerobot-v3`，`jcheng-dataset 0.2.0`，`dedup_images: true`，gripper stroke 0.0995 m |
| 授权 | `chat-2026-11-29-merchandise-teach`（私有，不进入 git） |
| 软件记录 | contract `sha256:8bc92d18…`，`git_dirty: true`（导入时工作树不干净） |

**判读**：字段、图像、测量和时间对齐足以做只读回放；但 51 集是示教演示，**没有
试次级物体身份、在手窗口、相机/工位标定绑定和独立标签**。夹爪平台 35–43 mm 暗示
物体宽度约 35–43 mm，与 86 mm 托盘的 54–59.5 mm 闭合带不同；不能用同一 A 区间。

### 3.2 RG-2（2026-11-30，2 集）

- Orin 源：2 集 / 1,920 帧；`studio_edits.json` 将 ep1 标为 `excluded`，ep0 备注
  “first real capture-surface episode; 2026-11-30; 63.6 s at 30 fps”。
- 训练副本：2 个目录各 1 集 / 1,854 帧（同一有效集的两个副本）。
- 标签：无；outcome 字段未提供试次结论。
- 判读：1 个可用试次，仍缺身份、在手窗口与独立标签。

### 3.3 RG-3（2026-12-01 受监督抓取，4 次）

| 会话 | 试次 | 闭合行程 | 记录结果 | 留持可判性 |
|---|---|---|---|---|
| `20261201_pick_place` | 1 | 58.1 mm | lift + transport + seat + release，`after_lift.png` 一张 | 单张静态图；无连续窗口；落座无独立传感器 |
| `20261201_tray_retry_pick_place` | 3 | 47.1 / 58.1 / 57.8 mm（另一份记录写作 54.1 mm） | attempt 1 jam + lift `UNKNOWN` + ~98° sag；retry 1 “place 1 slid the tray out”；retry 2 未落座 | 只有失败后裁剪图/最终 JSON；无滑移时刻连续帧 |

- `20261201_close_lift_gate/README.md` 的表格把 tray retry 的 retry 2 记为 **54.1 mm**，
  而 `20261201_tray_retry_pick_place/README.md` 的摘要写 **57.8 mm**。两次记录指向
  同一次/相邻尝试但数值不一致；G0-R1 已记录 57.0/56.0/54.0 的带漂移。**尝试身份
  本身不可靠**，只能计 `unresolvable`。
- 这两个会话是“夹爪闭合行程不是留持”的直接反例：58.1 mm 在“好带”内，仍在 place
  阶段滑出；55.7 mm 在 2026-12-06 被 A 接受，抬起完成，但侧视校正始终未落座。

### 3.4 RG-4（2026-12-04…06 servo place-side）

- 目录只含单帧/多帧静态图、`measure.json`、`place_result.json` 与日志；没有从闭合
  到释放的连续视频。
- 标签键只有 place 级 `seated` / `insert_ok`；**没有** `held`、`slip`、`retained`。
- `runs_20261206/place_side/place_result.json`：`insert_ok: true`，但 `post.seated:
  false`，`post.dy_mm: -7.0`。`insert_ok` 是命令/插入标志，不是物理落座，更不是留持。
- `full_run12.log`：close travel **55.7 mm**（带 54.0–59.5，accept）→ lift
  `COMPLETED` → 侧视校正 dx **−15.88 → −12.51 → −14.80 mm**，d040 时 dx **−21.29 mm**
  → 仍未落座。该试次说明 A 接受闭合行程后，物体仍可能在后续阶段失位；本实验的
  留持标签应记录“是否仍在手”，而不是“是否落座”。

### 3.5 RG-5 / RG-6

- RG-5：`jcheng-perception/docs/RETENTION_OBSERVABILITY.md` 记录 JCR-MMR-002/AR5
  978 集 / 565k 帧，视频在 Orin；不同机体、无在手标签。未重新扫描。
- RG-6：`merch_ep50_return.json` 是 6 关节轨迹；Orin `captures/*.jsonl` 是 4 个
  关节轨迹；无图像，无法做视觉留持。

## 4. 已有回放

| 项 | 数量 | 证据 |
|---|---|---|
| DTC 批量观察回放（2026-12-06） | **51/51 集**，25,541 帧，coverage 1.0，全单调，摘要唯一，状态重建误差 0.0 | `jcheng-learning` `evidence/20261206_dtc/batch_replay.json` |
| 本会话只读回放 | **1 集**（ep_0000，511 帧，digest `sha256:52d33095…`） | `logs/learning_replay_ep0000.log` |
| 留持回放（B/C） | **0** | 本实验未执行 |

已有 51/51 回放证明字段与实测状态可读、可复现；它**不是**留持回放，也没有任何
retention 标签。

## 5. 门槛判定

| 门槛 | 要求 | 实际 | 结果 |
|---|---|---|---|
| 正例 | ≥ 10 | 0 标注（1 候选静态图） | **FAIL** |
| 负例 | ≥ 10（`slipped` + `lost-or-empty`） | 0 标注（2 候选文字记录） | **FAIL** |
| 物体身份 | 试次级 | 任务名/托盘，无试次 id | **FAIL** |
| 连续在手画面 | 闭合前 0.5 s 到抬起后 1 s | 51 集有连续帧，但在手窗口未标注；system/servo 只有静态图 | **FAIL** |
| 时间对齐 | 帧/状态/事件可对齐 | 工具级 0.0 ms 偏差；无相机-总线同步测量 | **PARTIAL** |
| 标定 | 相机 + cell + TCP/夹爪绑定到会话 | 只有关节范围；无相机/cell；11-29 早于 11-30 标定包 | **FAIL** |
| 独立标签 | 盲于 B/C | 0 | **FAIL** |
| 确认试验 | 30 正 + 60 负 | 0 | **FAIL** |

**结论：数据门禁未通过。** 真实配对回放记为 **Inconclusive**；本轮不生成 C，也不
宣称 B 的准确率。A 只能作为诊断信号，且区间必须按物体重建。

## 6. 缺失的片段与标签

要进入可行性筛查（10 正 + 10 负），至少需要：

1. **试次片段**：每次抓取一段连续视频/帧序列，覆盖闭合前 0.5 s、抬起、搬运、释放
   后 1 s；顶部必选，腕部可选。负例要包含：抬起中滑移、抬起到一半掉落、空夹闭合、
   闭合后未离台。
2. **物体身份与宽度**：试次级 object id（托盘/空盒/瓶子）与夹持方向上的实测宽度；
   不能再用“商品整理”一个任务名覆盖全部。
3. **事件时间**：闭合、抬起开始、首次可见滑移/脱出、释放、结束；由标注者从画面
   标出，不采用控制命令时间冒充。
4. **标定绑定**：该会话的相机内参/外参、cell/工位变换、TCP 与夹爪单位；标定版本
   与视频哈希一起冻结。
5. **独立标签**：`held / slipped / lost-or-empty / unresolvable` + 置信度 + 理由；
   标注者不看 B/C 输出；标签文件只交评分器。
6. **拒绝样本**：遮挡、陈旧、乱序、错目标、丢帧各至少若干条，单独统计，不并入
   负例。
7. **切分清单**：按录制会话分开发/验证/最终留出；清单与所有哈希在回放前冻结。
8. **C 的开发材料**：同一工位、同一物体族的开发示教；记录生成耗时与 token 成本。
9. **A 的物体专属区间**：空夹闭合平台与“夹住该物体”的平台，各至少 5 次重复；不能
   沿用托盘的 54.0–59.5 mm。

## 7. 局限

- 本审计只读本机与 Orin 的目录/元数据；未访问任何原始视频内容，未做逐帧人工复核。
- `held`/`slipped` 候选来自文档与操作者记录，不是独立标签；不能用于评分。
- 51 集演示均为“示教完成”的片段，但其物理留持未被独立验证；`release_after_grasp`
  只能说明夹爪后来张开，不能说明搬运中一直在手。
- 2026-12-01 的闭合数值存在 57.8 vs 54.1 的记录冲突；本审计不替任何一方裁决，只
  将其计入 `unresolvable`。
- 本审计没有新增硬件证据；所有结论为离线数据审计（证据等级 C/D），不是 L1–L5
  实机验证。
