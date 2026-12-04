# PiPER v1.1 回放 0/101 的根因与 1124-100 仿真基线

- **类型**：回放/数据审计（5090 上只读数据 + MuJoCo 回放；未改数据集、未上真机）
- **日期**：2026-12-03
- **来源**：`ums-5090@192.168.5.37` 的 `~/rjx/piper_x/dataset/1124-100`、
  `~/dataset/1123-50`，以及 `~/wyt/piper_kit` 的 `tools/replay_kit.py` 与 `mujoco/`
- **归属**：`rjx`/`wyt` 两条工作树都是本生态负责人本人的工作（2026-12-03 确认）。
- **取代**：`piper-x-sim-sync-v11.md` §3–§5 中“0/101 根因 = 28.7 mm 闭合偏置/台面”的结论；
  28.7 mm 是 v1.1 夹爪的真实开口偏置，但不是 0/101 的根因，`--bench-dz 0.028` 只是 workaround。

## 1. 结论

**1124-100 的 `action` 不是已到位姿态。** 它是在真机上记录的下发目标，而
`observation.state` 是实测到位。1124 的从臂在伸展抓取位姿下有明显负载/柔度下垂，
两者在抓取帧相差 J2 **−3.39°**、J3 **−1.91°**，垫片中点 z 差 **+33.8 mm**；
1123-50 在同一规则下 J2 差 **+0.03°**。原样用 `action` 回放，仿真把目标当已到位姿态，
手臂比真实高约 34 mm，所以 0/101。

**正确回放口径：手臂用 `state`，夹爪仍用 `action`。** 同一套 kit、同一批 episode：

| 回放方式 | 1124-100 夹起 | 放好 |
|---|---|---|
| 原样 `action` 控制双臂 | 0/9 | 1/9 |
| 手臂 `state` + 夹爪 `action` | **64/101** | **68/101** |

- 101 局：64 picked（63.4%）、68 placed（67.3%）、0 dropped；
  **0 条 picked-not-placed**（64 条夹起的全部放好）；
- 残余 32 条 not placed：28 条有接触但不夹起（合爪高度在盒顶边，`pads_above_box_top`
  中位 +11.4 mm；picked 中位 −3.2 mm），4 条无接触/极端偏高（ep23/29/37/44）。

## 2. 为什么不是关节零位

- 1123-50 的 `action`/`state` 在抓取帧几乎相等；1124 的差集中在 J2/J3，且随姿态/重力矩
  变化：1124 ep0 的 123 个准静态、未限位帧上，J2 差与模型重力矩相关系数 **+0.96**
  （τ≈−9.9 N·m → −3.66°，τ≈−5.1 → −2.24°），是**负载/柔度**，不是常数零位。
- 把 `state` 送进同一 MJCF 能复现抓取（64/101），说明编码器/模型的关节零位与 state 自洽；
  如果 1124 的从臂被重新设过零位，state 回放不会复现。
- 起点位姿不能当零位基准：两集首帧 J4/J5 中位数差 6.5°/4.4°，但跨局标准差有 9.2°；
  `grasp_env.py` 自己的 `HOME_STATE` 注释写明旧数据集 j4–j6 差 15–25°。

## 3. 残余 32 条：sim 接触限制，不是盒子宏观几何

真机盒子实测（owner，2026-12-03）：**128×86×42.93 mm；外层壁厚 8.5 mm；内层 2.3 mm；
网格 16.8×16.8 mm（12 格 4×3 半透明塑料盒）**。按此建了 12 格深孔板（8.5 mm 外边 +
2.3 mm 底/内壁 + 16.8 mm 格子 + 顶部 2.3 mm 边框环），并试了 solid / hollow / 粗格 /
70 mm 盒 / bench / `t_g=t_c+4` / kp / 盒质量。全 101 结果：

| 模型 | 全 101 夹起 |
|---|---|
| baseline（FK 中点、solid 44 mm、`t_g+10`） | **64** |
| solid + 逐局 `placement.json` 盒顶位姿（全量） | 44 |
| hollow 2 mm 外壁 + 粗格 40×20 | 54 |
| 实测 12 格板（8.5 / 2.3 / 16.8），32 条子集 | 14/32 |
| 实测 12 格板（全量） | 未跑；子集不优于粗格 |

**结论**：盒子外壁厚度、格距、格数这些宏观参数改完后，结果在 13–19/32 之间摆动；
真正敏感的是**爪-盒顶边/格子接触**——sim 是 3 mm 平垫片 + 位置伺服，真实是 8.5 mm
外沿 + 2.3 mm 格壁 + 橡胶垫的摩擦/圆角。当前最佳仍是 baseline **64/101**；剩余 32 条
作为 sim 接触限制记录，不再用逐局盒模型替换。

## 4. 落地的代码改动

canonical `~/wyt/piper_kit/tools/replay_kit.py`（已备份 `.bak-arm-source-20261203`）：

- 新增 `--arm-source {state,action}`，**默认 `state`**；夹爪始终用 `action`；
- `--gap-warn-deg 2.0`（告警）+ `--gap-strict`（拒绝）；结果写入
  `arm_source`、`action_state_gap_deg_at_tg`、`action_state_gap_max_deg_at_tg`、
  `action_state_pad_mm_at_tg`；
- 并回 `--bench-dz` 与 `pad_z_at_tg_mm`/`pads_above_box_top_mm`/`min_pad_box_dist_mm`
  等诊断；报告标题按数据集名生成。
- 仓库没有 remote，改动只做本地提交；可复现的 diff 见
  [`experiments/20261203-piper-v11-replay/replay_arm_source_gap.patch`](../../experiments/20261203-piper-v11-replay/replay_arm_source_gap.patch)。
- 仓库侧（`jcheng-simulation` PR #13）：`--scene-variant analysis` 把 64/101 所用的
  128×86×44 mm 盒 + 28.5 mm 垫片场景复制到 `runs/<out>/scene_analysis/` 后编译；
  全 101 复跑逐局与 2026-12-03 结果一致，见
  [`repro_analysis_variant.md`](../../experiments/20261203-piper-v11-replay/repro_analysis_variant.md)。

## 5. 复现与边界

- 数据：`1124-100` 101 局 / 63,241 帧 / 30 Hz；`1123-50` 50 局 / 45,363 帧。
- 环境：MuJoCo 3.17.0，`~/wyt/envs/lr_mj317/bin/python`；回放用
  `tools/replay_kit.py --goal tray --arm-source state --scene-variant analysis`。
  checked-in 基线场景是 124×82×45 mm 盒 / 25 mm 垫片（ep0 smoke 通过），
  64/101 必须加 `--scene-variant analysis`。
- 101 局逐局结果：[`full1124_state_summary.md`](../../experiments/20261203-piper-v11-replay/full1124_state_summary.md)（节选）；
  完整 `results.json` 在 5090 `runs/full1124_state/` 与 `runs/full1124_analysis/`，
  项目工作区 `phase1-piperx-absorb/verify-a1/joint_zero_check/{full1124_state,full1124_analysis_variant}/`。
- 未决：`ums-piper` 上 1124 的精确录制参数（`speed_pct`/`mode_ctrl_every_n`/`slew_limit`/
  从臂身份）决定 droop 的最终原因；5090 无该主机的日志/历史。
- 未改数据集、未上真机、未提交盒模型/kp/mass。
