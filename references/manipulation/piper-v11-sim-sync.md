# PiPER v1.1 仿真同步证据索引（A1 手指 / 相机 / 托盘 + B12 放置）

- **类型**：证据索引 / 只读审计快照（未重跑仿真、未回放数据）
- **日期**：2026-12-03
- **来源**：`ums-5090@192.168.5.37` 的 `~/wyt/piper_kit/runs/{sim_sync_09,sim_sync_13}/`
- **归属**：`wyt`/`rjx` 工作树都是本生态负责人本人的工作（2026-12-03 确认）。
- **关联**：几何边界与改动清单见 [piper-x-sim-sync-v11.md](piper-x-sim-sync-v11.md)；
  0/101 回放根因与 64/101 基线见 [piper-v11-replay.md](piper-v11-replay.md)。

## 1. 版本边界

| 时刻 | 改动 |
|---|---|
| 2026-11-24 18:25 | v1.1 手指网格（104 KB→328 KB）、`gripper_pad_v11.stl`（54×20×3 mm）、每指 2 片平板接触盒（原 8 片梯形）、两臂腕部相机支架 v2（仿真中移动 27.0 mm、转约 15°） |
| 2026-11-25 09:02 | 黑色托盘（135×93×9 mm，方块拼碰撞） |

`1124-100` 属于 v1.1 组；`1119`、`1119_tables`、`1123-50`、`piper_sim_mimicgen_20261122`、
`mix_1119_sim25` 属于原装组。两组不可混训/对比。

## 2. 证据（`experiments/20261203-piper-v11-sim-sync/`）

### 2.1 `sim_sync_09/`（v1.1 同步审计）

- `A1_changes.md` / `A1_mesh_checks.txt` / `A1_source.diff` / `summary_A.md` —
  改动清单、网格 mtime/MD5、源 diff、A 段自检（夹起/入托盘）。
- `summary_B.md` / `A2_gripper.json` / `A3_tray.json` — B 段对 `1124-100` 的夹爪/托盘分析。
- `A4_*.json` / `A4_*.log` / `A5_render.json` — 旧标签/新场景回放、渲染检查。
- `B12/placement.json` — 101 局的 vision `xy`/`yaw`、`B_cm`/`C_cm`、`grip` 帧
  （`closed_frame`/`grasp_frame`/`lift_frame`/`release_frame`/`opening_pct`/`fk_z`）。
- `B12/survey.json` / `replay_results.json` / `view_metrics.json` / `native_fk.log` /
  `views.log` — B12 放置回放与视觉/FK 对照。
- `current_frame/`、`legacy_tag/` — 当前帧/旧标签的回放结果与文档。

### 2.2 `sim_sync_13/`（几何交叉核对）

- `placement.json` — 与 B12 同结构的 101 局放置/抓取数据，回放实验的逐局盒位姿来源。
- `diagnosis.json` / `diagnosis_geometry_crosscheck.json` — 0/101 的几何/接触交叉诊断。

## 3. 关键事实

- 1119/1123-50 原装组：`1123-50` 夹 82 mm 盒读数 81.31%，偏置≈0。
- 1124-100 v1.1 组：`grasp_opening` 中位 57.29%，按 v1.1 闭合偏置 28.5 mm 换算
  ≈85.7 mm，对应实测 128×86 mm 盒子的 86 mm 宽。
- 实测盒子（owner 卡尺，2026-12-03）：**128×86×42.93 mm；外层壁厚 8.5 mm；
  内层 2.3 mm；网格 16.8×16.8 mm（12 格 4×3 半透明塑料盒）**。
- 回放：手臂用 `state`、夹爪用 `action` ⇒ **64/101 picked / 68/101 placed，
  0 picked-not-placed**；原样 `action` 是 0/9。残余 32 条是爪-盒顶边/格子接触的
  sim 限制；solid/hollow/12 格板/70 mm/bench/`t_g+4`/kp/mass 都没有净收益。
- 详见 [piper-v11-replay.md](piper-v11-replay.md)。

## 4. 代码与落点

- 代码已抽入项目工作区 `phase1-piperx-absorb/5090/wyt/piper_kit/`（A14）：
  `tools/replay_kit.py`（`--arm-source` 默认 state、gap 守卫）、`kit_goal.py`、
  `mujoco/` 的 v1.1 `config/custom/envs/expert/models/parts/scenes/scripts/train/docs`。
- canonical `wyt/piper_kit/tools/replay_kit.py` 本地提交 `fdd6270`；该仓库无 remote。
- 代码进 `jcheng-simulation` 时遵守该仓资产策略：**资产不进 git**（`scripts/fetch_piper_x_assets.sh`
  + `~/.local/share/jcheng/assets/piper_x`），只带代码/配置/场景 XML；`mujoco/assets`
  （11 M）进资产库或走 fetch。

## 5. 边界

- 本目录只含文本/JSON；`sim_sync_09/images/`、`B12/*.png`、`sim_sync_13/images/`、
  `sim_sync_13/traj/`、`sim_sync_13/geometry_before.json`（29.8 M）未复制，原文件在 5090。
- 未搬权重、数据集本体、厂家受限资产；未改源端。
