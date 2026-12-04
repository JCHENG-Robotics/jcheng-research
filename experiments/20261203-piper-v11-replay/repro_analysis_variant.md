# 分析场景变体的可复现回放（2026-12-04）

`jcheng-simulation` 的 `wyt/tools/replay_kit.py` 现在用
`--scene-variant analysis` 重建 64/101 所用的分析场景：盒
`0.0640 × 0.0430 × 0.0220 m`（128×86×44 mm），两指垫片碰撞盒 z 从 `0.0140`
改到 `0.01575`（闭合间隙 25 → 28.5 mm）。它把场景和 5 个 `parts/*.xml` 复制到
`runs/<out>/scene_analysis/` 后编译，因此盒惯量与碰撞包围球和原 XML 变体一致，
不是编译后改 `mjModel`。

## 命令

5090，`~/wyt/envs/lr_mj317/bin/python`，MuJoCo 3.17.0：

```bash
cd pipelines/piper_x_mujoco/wyt
python -B tools/replay_kit.py --data ~/rjx/piper_x/dataset/1124-100 \
  --out runs/full1124_analysis --goal tray --arm-source state \
  --scene-variant analysis
```

前提：`wyt/agx_arm_urdf` 和 `wyt/mujoco/assets` 已按
`scripts/install_piper_x_mujoco_assets.sh` 建好（本次用 kit 的 URDF/assets 符号链接）。

## 结果

| 指标 | 值 |
|---|---|
| 登记 / 回放 | 101 / 100（ep6 no_grasp） |
| picked | **64/101** |
| placed | **68/101** |
| dropped / on_tray_tilted | 0 / 2 |
| errors | 0 |
| picked-not-placed | 0 |

与 2026-12-03 的分析副本 `runs/full1124_state/results.json` 逐局比对：
101 局的 `status`、`picked`、`placed`、`dropped`、`t_c`、`t_g`、`t_release`、
`hold_pct`、`max_bottom_lift_cm`、`both_contact_frames`、`min_pad_box_dist_mm`、
`pad_z_at_tg_mm`、`pads_above_box_top_mm`、`box_init_z_mm` **全部相同（0 处差异）**；
ep0 的 `joint_rms_deg` / `gripper_rms_mm` 也逐位相同。

证据文件：项目工作区
`phase1-piperx-absorb/verify-a1/joint_zero_check/full1124_analysis_variant/`
（`results.json` + `summary.md`）；5090 同目录另有生成的 `scene_analysis/`
scene/parts。

## 边界

- `analysis` 仍是 44 mm 盒，不等于实测 42.93 mm；残余 32 条仍是 sim 接触限制。
- checked-in 基线场景（124×82×45 mm / 25 mm）仍是默认；它的 ep0 smoke 通过，
  但全 101 数字不适用。
