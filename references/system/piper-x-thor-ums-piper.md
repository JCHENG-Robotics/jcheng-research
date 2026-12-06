# PiPER X 采集主机 `ums-piper`（Jetson Thor）：主机、驱动栈与录制参数

- **类型**：只读盘点（`ssh` 登录后 `ls`/`find`/`df`/`ip`/`ps`、读文本与 JSON；
  未运行 Python 训练、未加载权重、未下发任何运动指令）
- **访问日期**：2026-12-05（首次登入）、2026-12-06（补记记录归档）
- **来源**：`ums-piper@192.168.5.19` 的 `~/`（`lerobot_piper_local/`、
  `run_piper_rollout.sh`、`piper_config.json`、`thor_crash_test_plan.md`、`PycharmProjects/`）
- **本地快照**：`3P1_renew/phase1-piperx-absorb/ums-piper/`（镜像源端 `~/` 路径；
  代码/文档为实体文件，SHA-256 见 `manifest/ums-piper-code.sha256`）
- **阅读范围**：`~/` 一级目录与体积、`piper_config.json` 全文、`lerobot_piper_local`
  的 `README.md`/`USAGE.md`/git 状态/文件清单、`run_piper_rollout.sh` 参数、
  conda env 列表、CAN 与 video 设备节点。**未**读 `~/PycharmProjects` 源码、
  `~/wyt_dsrl`、`~/logs`

RLT 项目本身另见 [piper-x-rlt-thor.md](../manipulation/piper-x-rlt-thor.md)。

## 1. 主机

| 项 | 事实 |
|---|---|
| 地址 / MAC | `192.168.5.19` / `90:de:80:51:6e:21`（与开发机同网段 `192.168.5.0/24`） |
| 平台 | aarch64 Jetson（Thor/Orin 同代），内核 `6.8.12-1029-rt-tegra`，**PREEMPT_RT** |
| 系统 | Ubuntu 24.04.5 LTS |
| 内存 / 盘 | 59 GiB / 914 G NVMe（读取时用 356 G） |
| ROS | **`/opt/ros` 不存在** —— 不是 ROS 2 主机，全栈走 conda |
| conda | `miniforge3/`，env `lr`（主用）、`flashrt`、`lingbotvla`、`sla` |
| 使用状态 | 读取时处于**有人在用**状态（ZCode server 以该账号运行；`piper_RLtoken` 当日仍有改动） |

**接入方式**：口令是**单个 ASCII 空格**。`sshpass -f <只含一个空格的文件>` 可用；
`rsync -e "sshpass -f … ssh"` 会失败（rsync 重新解析 `-f` 当作自己的 filter 参数），
须用包装脚本作 `-e`。主机关机时表现为 ARP `FAILED`（不是超时），需先上电。

## 2. 驱动栈状态

| 项 | 事实 |
|---|---|
| CAN | 只有 `can_leader1`、`can_follower1` **UP**；`can_leader2`、`can_follower2` 不在 |
| CAN 命名 | `/etc/udev/rules.d/99-piper-can.rules` 按**适配器序列号**固定；配置源 `~/piper_config.json` |
| 臂配置 | `piper_config.json`（2026-11-26）记 4 臂：`leader_1`/`follower_1`/`leader_2`/`follower_2`，`bus_info` 形如 `1-4.2.3:1.0`，firmware 均 `S-V1.9-1`；另有两份历史 `.bak`（`-131757`、`-2arm`） |
| 相机 | `/dev/video0..17` 共 18 个节点；README（2026-11-27）记在用 2 路：腕部 Gemini 305 `CV2C86100192`、俯视 Gemini 335L `CP2C863001B6`，640×480@30、MJPG，按序列号解析 |
| 硬件口径 | 已由双腕降为**单臂**（README 2026-11-27 起声明；旧双腕说明保留作历史） |

## 3. 录制与推理参数

`run_piper_rollout.sh`（364 行）与 `piper_record.py`（774 行）：

| 参数 | 值 |
|---|---|
| `PIPER_IMAGE_UNIT` | `float`（π₀.₅ 训练输入 0–1，脚本内置） |
| `--robot.speed_pct` | 50 |
| `--robot.mode_ctrl_every_n` | 0 |
| `--robot.max_relative_target` | 4.0 |
| `--robot.slew_limit` | 6.0 |
| `--inference.queue_threshold` | 45 |
| `--fps` | 30（`piper_record.py` 默认） |
| `--speed-pct`（录制） | 默认 100 |

双臂旧口径仍保留 `--arms both|left|right` 分支（左右各一套同名参数），权重维度与
`--arms` 不一致时脚本会报错退出。

## 4. 代码版本状态

`~/lerobot_piper_local` **无 git remote**，14 个提交（HEAD 2026-11-24 15:50
`2663938 fix(gripper)`），但读取时工作区有 **7 个已修改未提交**
（`bimanual.py`、`follower_speed.py`、`leader_feedback.py`、`pyagx_bus.py`、
`piper_record.py`、`piper_web.py`、`README.md`）+ **8 个未提交新文件**
（`flashrt_pi05.py`、`flashrt_pi05_rl.py`、`piper_dagger.py`、`dagger_console.py`、
`piper_observe_flashrt.py`、`piper_observe_flashrt_single.py`、
`bench_flashrt_precision.py`、`USAGE.md`）；`run_piper_rollout.sh` 由 236 行增至 364 行。
该状态的唯一副本即上述本地快照。

第三方工作树 `~/PycharmProjects/`（45 G）按上游 pin 记录、未搬运：FlashRT
`f4fb6635`、lerobot `45a0756d`、RLinf `461104f2`、Lingbot-VLA2 `4c81dc4`；`DAgger/`、
`SLA/` 无 git 历史。

## 5. 与 JCHENG 的关系

| 内容 | 落位 | 状态 |
|---|---|---|
| 速度/限幅/队列常量 | 本记录 + 吸收台账 A16 | 可改写入 `0.6/0.7` 接口文档的 PiPER 章节 |
| 数采台与 DAgger 接管（`piper_web.py`/`piper_dagger.py`） | 吸收台账 A16 | 仅记录，未入仓 |
| **`lerobot` fork 的操作员暂停/复位补丁**（`rollout/pause.py` 386 行 + `strategies/base.py` 11 行；`PIPER_PAUSE_CMD`/`PIPER_RESET_CMD` 环境变量文件通道） | 吸收台账 A25 + `jcheng-interfaces` `docs/proposals/operator-pause-channel.md` | 已记录；暂停是会话概念（拒下发 + 保持，不录数据），复位是 ≈3 s 插值运动且仅暂停时生效 |
| 主机身份 | `jcheng-devices` `registry/identity.yaml` | **已登记** `JCR-EDGE-002`（`kind: asset`，别名 `ums-piper`/`ums-piper-19`），2026-12-06 |
