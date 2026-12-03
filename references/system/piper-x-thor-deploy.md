# Jetson Thor 上的 π₀.₅ / FlashRT 部署笔记（本人工作树）

- **类型**：本人工作树审计（只读；**未在 Thor 上启动任何 Python、未导入包、未运行
  机器人程序**）。所有事实来自文件与目录内容，不来自运行观察。
- **访问日期**：2026-12-03
- **来源**：`ums-5090@192.168.5.37` 的 `~/wyt/refs/thor/`、`~/wyt/refs/thor_drivers/`
  （含 `zcode_flashrt_notes/` 6 篇带 YAML front-matter 的笔记）、`~/wyt/refs/FlashRT_src/`
  （`f4fb66355a2c6fd43a67e02f7dc93ed70fa58c9d` 的现场副本，仅记录，未搬运）
- **本地快照**：`3P1_renew/phase1-piperx-absorb/5090/wyt/refs/{thor,thor_drivers}/`
  （2.2 MB，SHA-256 见同目录 `manifest/5090.sha256`）
- **阅读范围**：`thor/ENV.md` 全文、`thor/{pretrained_model.config.json,
  pretrained_model_flashrt.config.json,run_piper_rollout.sh,vla_backend.py}`、
  `thor_drivers/` 目录树与 `zcode_flashrt_notes/` 全部 6 篇。
  **未**读 FlashRT 源码，**未**验证任何延迟数字

## 1. 环境事实（A 级，文件读取）

| 项 | 事实 |
|---|---|
| 环境 `lr` | Python 3.12.16，torch 2.14.1+cu130，LeRobot **0.7.1**（可编辑安装，源码 `~/PycharmProjects/lerobot/src`） |
| 环境 `flashrt` | **未发现** torch 和 LeRobot；`run_piper_rollout.sh` 明确用 `lr` 的 python 调 `lerobot-rollout`。FlashRT 实际用哪个环境未确认 |
| 两份模型 config | `pretrained_model/config.json` 与 `pretrained_model_flashrt/config.json` **逐字节相同**（3134 B，MD5 `1bb28173…`） |
| 精度 | Thor 上是 **FP16，不是 BF16** |

## 2. 双臂 PiPER 真机接口（A 级，逐行带源码行号核对）

详见 `thor_drivers/lerobot_robot_piper` 与 `lerobot_piper_local`：

- 构造：`BiPiperFollowerConfig` 注册名 `bi_piper_follower`；插件靠 `.pth` 导入注册。
- 观测：14 个浮点键 `left_joint1.pos` … `right_gripper.pos`；**关节归一化 −100…100，
  夹爪是 0…100 开度读数，不是度或毫米**。
- 动作：同一组 `.pos` 键发**绝对位置**目标；返回的是插件处理后的目标，**不是传感器
  读数** —— 适配器必须区分"策略目标 / 实际下发目标 / 观测位置"三者。
- 限速平滑：两臂 50% 速度、`mode_ctrl_every_n=0`、`max_relative_target=4.0`、
  `slew_limit=6.0`、`smoothing_alpha=0.4`；设斜率后以**上次下发**为基准，先平滑再裁
  关节增量；夹爪直通不做这一层。
- 保持/断开：普通位置模式支持末次目标保持；双臂 `disconnect()` 用
  `disable_torque=False`，先关相机再断总线，**不主动卸力**；pyAgxArm 阻抗路径断流
  行为不同，插件断开前用 `hold_position`（`move_j`）锁姿。
- 相机：按 USB 序列号解析（左腕 `CV2F861000LH`、右腕 `CV2C86100192`、俯视
  `CP2C863001B6`），只开编号最小的 YUYV 彩色节点并读帧验证，再以 MJPG 接入；
  **不要写死 `/dev/videoN`**。
- 图像：原启动器 480×640×3、30 fps、MJPG；`PIPER_IMAGE_UNIT=float` 时插件已转
  `float32 [0,1]`，**不要重复除 255**。

## 3. FlashRT prefix 探针（A 级，代码读取；S 级为作者本机实测，未复现）

RL token 的 `z_rl` encoder 需要 π₀.₅ prefix（968×2048）。FlashRT 原本只返回动作，
当时退回 LeRobot PyTorch（约 450 ms，慢 4 倍）。笔记指出前提错误：

- prefix **已经存在**：Thor encoder 把最终 hidden state 留在常驻 buffer `_enc_x`，
  只是没人读出来。replay 后一次 `_prefix_probe[:Se].copy_(_enc_x[:Se])` 即可，
  **裸拷贝 0.042 ms**，带探针的完整 FP16 推理 **145.6 ms**。
- `last_prefix` 是 view，下一次 `infer` 会覆盖，**要 `.clone()`**。
- **两种合法但不同的取法**（"形状相等不是证据"）：
  - `state_prompt_mode="fixed"` + `capture_prefix=True`：968 行，`last_prefix_valid`
    **828 行**（padding 在设备侧 mask）；无 FA4。
  - 预 tokenize 并 pad 到 200 再 `set_prompt(ids)`：968 行**全部视为有效**，FA4 可用，
    但 pad token 参与 attention。
- 切换前必须对齐三件事：padded 还是 exact-length（且 padding 是否被 mask）、
  `state_prompt_dim` 14 还是 32、FP16 激活是否可接受；并在同一帧上与 PyTorch 比
  `z_rl` 余弦。

## 4. 与 JCHENG 的关系

| 内容 | 落位建议 | 状态 |
|---|---|---|
| 双臂 14 键接口、限速/保持/断开语义、相机序列号 | `jcheng-interfaces` 的 PiPER profile/接口文档（`docs/proposals/piper-x-robot-profile.md` 的补充材料） | 待并入 |
| FlashRT prefix 探针与 padding 口径 | 本记录；部署侧（Thor/AGX）实现前必读 | 已记录 |
| `thor_drivers` 代码本身 | 只作参考，不入仓（厂商/上游派生 + 未验证） | 已快照 |

## 5. 已执行 vs 推断

- **已执行**：文件读取、字节比对（两份 config 相同）、目录树核对、SHA-256 快照。
- **作者实测（S 级，属作者系统）**：0.042 ms 拷贝、145.6 ms 推理、prefix 行余弦
  ≥0.999984。
- **推断（C 级）**：`flashrt` 环境到底怎么跑 FlashRT；Thor 上 968 行 prefix 与我们
  训练侧 mask 是否同口径（未核对）。
