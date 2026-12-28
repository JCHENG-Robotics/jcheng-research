# AgileX NERO 关节限位与速度实测（两台臂，2026-12-28）

在两台 NERO（固件均为 1.21）上，逐关节对照了用户手册、控制器读出值与实际运动。编程时应以控制器读出的限位为准：除 J7 外，角度限位都与手册不同；J4 的限速是 180°/s，而手册写的是 225°/s。两台臂的控制器参数相同，实测结果基本一致。

| 项目 | 结果 | 口径 |
|---|---|---|
| 角度 | 两台臂各 14 个方向全部到位 | 5% 速度，走到控制器限位内 2°；机械硬限位未测 |
| 达到手册速度的关节 | J1、J3（180°/s） | 100% 档，电机反馈峰值 |
| 与手册不符 | J4：手册 225°/s，控制器 180°/s | 75% 档反馈峰值约 136～138°/s，按 180°/s 折算为 135°/s |
| 未能判断的关节 | J2、J5、J6、J7 | 行程太短，加速不到手册速度 |
| 速度百分比不变时会变慢 | 后续各段约为 171°/s × 百分比；改变百分比后的下一段恢复 | 触发条件由第二台臂 J5 的对照实验得出，内部原因未知 |
| 夹爪开合 | 6 次动作全部到位，误差 0.8 mm 以内 | 仅第二台臂，目标力 1 N，空载 |

状态：草稿，未经独立复核。证据等级按 C 处理：数据可追溯到本目录，但没有外部仪器，也不是 `jcheng-*/evidence/` 下的验收证据。每台臂每个速度档只往返一次，空载。

## AgileX NERO joint limits and speeds (two arms, 28 December 2026)

Two NERO arms (both firmware 1.21) were compared joint by joint against the user manual and the limits reported by their controllers. The two controllers hold the same values and the measurements agree closely. Program against the controller values: angle limits differ from the manual on every joint except J7, and J4 is limited to 180°/s where the manual says 225°/s. J1 and J3 reached their manual speed; J2, J5, J6 and J7 ran out of travel first. Repeating a move at an unchanged speed percentage runs slower, at about 171°/s × the percentage; changing the percentage restores the joint's own limit for the next move.

Status: draft, reviewer pending, evidence grade C. One round trip per speed setting on each arm, no payload.

[Method](design.md) · [Results and limitations](result.md) · [controller limits](data/controller-limits.csv) · [arm 1 segments](data/segments.csv) · [arm 2 segments](data/segments-arm2.csv) · [speed-setting experiment](data/speed-setting-experiment.csv) · [Private source digests](logs/sources.sha256)
