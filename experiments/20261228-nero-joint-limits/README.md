# AgileX NERO 关节限位与速度实测（单臂，2026-12-28）

在一台 NERO（固件 1.21）上，逐关节对照了用户手册、控制器读出值与实际运动。编程时应以控制器读出的限位为准：除 J7 外，角度限位都与手册不同；J4 的限速是 180°/s，而手册写的是 225°/s。

| 项目 | 结果 | 口径 |
|---|---|---|
| 角度 | 14 个方向全部到位 | 5% 速度，走到控制器限位内 2°；机械硬限位未测 |
| 达到手册速度的关节 | J1、J3（180°/s） | 100% 档，电机反馈峰值 |
| 与手册不符 | J4：手册 225°/s，控制器 180°/s | 75% 档反馈峰值约 136°/s，按 180°/s 折算为 135°/s |
| 未能判断的关节 | J2、J5、J6、J7 | 行程太短，加速不到手册速度 |
| 未解释的现象 | 同一档的返回段更慢，能匀速时约为 171°/s × 速度百分比 | 没有做对照实验，原因未知 |

状态：草稿，未经独立复核。只测了一台臂，每个速度档只往返一次，空载。

## AgileX NERO joint limits and speeds (one arm, 28 December 2026)

One NERO arm (firmware 1.21) was compared joint by joint against its user manual and the limits reported by its controller. Program against the controller values: angle limits differ from the manual on every joint except J7, and J4 is limited to 180°/s where the manual says 225°/s. J1 and J3 reached their manual speed; J2, J5, J6 and J7 ran out of travel first. Return legs were slower than outbound legs, for an unknown reason.

Status: draft, reviewer pending. One arm, one round trip per speed setting, no payload.

[Method](design.md) · [Results and limitations](result.md) · [72 motion segments](data/segments.csv) · [Private source digests](logs/sources.sha256)
