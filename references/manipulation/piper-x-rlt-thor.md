# Piper X — π₀.₅ + RL Token（RLT）第 2 阶段：Thor 上的 7D 单臂

- **类型**：本人工作树审计（只读快照，静态阅读；未运行训练、未加载权重、未下发运动指令）
- **访问日期**：2026-12-06
- **来源**：`ums-piper@192.168.5.19` 的 `~/piper_RLtoken/`（主机与环境事实另见
  [piper-x-thor-ums-piper.md](../system/piper-x-thor-ums-piper.md)）
- **版本**：**无 git 历史**，以 SHA-256 标识：`manifest/ums-piper-docs.sha256`（218 文件）、
  `manifest/ums-piper-weights.sha256`（40 文件）
- **本地快照**：`3P1_renew/phase1-piperx-absorb/ums-piper/piper_RLtoken/`（镜像源端
  `~/` 路径；`runs_thor/`、`runs_actor/` 为指向
  `ckwdata/02-Areas-领域/PiPER-ums-piper-real-machine/weights/` 的符号链接）
- **阅读范围**：`README.md` 全文、`docs/operations/任务看板.md`、
  `docs/runtime/FlashRT不暴露prefix的问题.md`、`docs/training/与论文差异清单与改造方案.md`
  头部、目录结构、`datasets/*/meta/info.json` 统计。
  **未**读 `cache_single7_2view_merged/`（22 G）、`cache_single7_blank3/`（25 G）、
  `data/`、`runs_actor/` 内容、任何权重张量
- **与第 1 阶段的关系**：同一项目的续作。第 1 阶段（5090 `~/rjx/rlt_piper_x`，14 维双臂）
  见 [piper-x-rlt.md](piper-x-rlt.md)；**两篇记录各自对应一个源组，不互相改写**

## 1. 结构变化

| 项 | 第 1 阶段（5090） | 第 2 阶段（Thor） |
|---|---|---|
| 包 | `rlt/`（6 模块） | `piper_rlt/{config,models,data,runtime,training,robot,console}` + `policy_rlt`、`rlt_policy` |
| 口径 | 14 维双臂、3 相机 | **7 维单臂、2 相机**（`wrist` + `top`），profile `single7_2view_sync` |
| 真机链路 | 无 | `RLTPolicy → PolicyServer → AdapterBackend → FlashRTPi05 → piper_follower_fb` |
| 执行节奏 | 未实现 | VLA 一次预测 50 步，RL 阶段只执行/记录前 **10** 步（作者称 sync 50/10） |
| 延迟 | prefix + encoder 36.6 ms（作者实测，未复现） | FP8 下 `server.infer` 约 **82 ms** |
| token | `runs/v6/token.pt`（18.9 M） | `runs_thor/s7v3`；explained variance **32.7%**、perm **1.057** |

文档层 20 篇；`archive/` 保留 2026-12-03 重构前 tarball（`pre_refactor_*`、
`pre_14d_removal_*`）与逐阶段 pytest 记录，可回溯 14D→7D 的删改边界。

## 2. 与第 1 阶段契约的差异

`z_rl` 仍为 1024 维，但观测与动作口径整体收窄：动作由 14 维降为 7 维
（`joint1..6.pos` + `gripper.pos`），相机由 3 路降为 2 路。README 声明：
**切换 VLA、相机路数或 `state_prompt_dim`/`prompt_len` 后必须重建 cache 并重训 token，
旧 actor 与旧 cache 一律失效**。

`runs_actor/` 的 README 与任务看板都记为"待训练/为空"，但**实际内容已非空**：
2026-12-04/05 产生了 6 个 7D actor checkpoint（`online_session08/09/15/16.pt`、
`online_session09_manual_20261204_114918.pt`、`online_latest.pt`，各约 4.2 MB），
伴随 `session08_100step.json`。14D 时期旧 actor 不可用于 `single7`。

`data/`（64 MB）保存真机 RL 会话原始件：`warmup_01_session01..16.npz`
（16 个 session，最大 8.2 MB）与 `ctl_cmd.json`/`reset_cmd.json`/`reset_status.json`。
本地快照已按源端路径收在 `ums-piper/piper_RLtoken/data/`。

## 3. 数据集（源端 `~/piper_datasets/`，LeRobot v3，30 Hz）

| 数据集 | 局 | 帧 | 特征数 | 口径 |
|---|---|---|---|---|
| `1119` | 100 | 90,268 | 10 | 双臂 3 相机 |
| `1123-50` | 50 | 45,363 | 10 | 双臂 3 相机 |
| `1124-100` | 101 | 63,241 | 10 | 双臂 3 相机（即 [piper-v11-replay.md](piper-v11-replay.md) 所指） |
| `1127` | 86 | 44,879 | 9 | 单臂 2 相机 |
| `1127-20` | 20 | 9,600 | 9 | 单臂 2 相机 |
| `1127-merged-local` | 106 | 54,479 | 9 | 单臂 2 相机（当前主集） |

本地快照：`phase1-piperx-absorb/ums-piper/piper_datasets/`（符号链接 → ckwdata）。

## 4. 夹爪归一化（跨阶段结论修正）

同一台机的 `~/lerobot_piper_local` git 历史显示：`a549d57` 曾改为**按各臂自己的行程
归一化**（主 103.3 mm / 从 67.5 mm），随后 `2663938` 判定为误判并**撤回，回到统一
99500**。因此 [piper-x-rlt.md](piper-x-rlt.md) §5 的"按索引、不按左右字面"结论不变，
但夹爪归一化**不得**按 per-arm span 处理。

## 5. 与 JCHENG 的关系

| 内容 | 落位 | 状态 |
|---|---|---|
| `piper_rlt` 包（runtime/robot/console/training） | 本记录 + 吸收台账 A17 | 仅记录，**未入仓**；依赖真机 + FlashRT + lerobot 0.7.1 |
| FlashRT prefix 不可导出 | 本记录 + [piper-x-rlt.md](piper-x-rlt.md) §3 | 源端文档给出全文结论；仍未复现 |
| 7D 单臂 profile 与 6 套数据集 | `jcr-mmr` 侧 | 待 owner 决定是否按 `single7_2view_sync` 建 profile |

## 6. 已读 vs 未读

- **已读**：`README.md`、任务看板、2 篇 docs、目录树、数据集 `info.json`。
- **未读**：两套 cache、`data/`、`runs_actor/`、`piper_rlt` 源码逐文件、权重张量。
- **未执行**：任何训练、推理、rollout、探针。
