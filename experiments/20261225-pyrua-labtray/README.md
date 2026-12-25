# PyRUA-LabTray · 四槽固定策略 120 轮压测与统一链路迭代

**2026-12-25 · 固定版本 `l1.0-staged-reauth-v2`（120 轮）+ 同日工程迭代 `v3`–`v4.4.2`**

接续 [2026-12-24 冻结复核](../20261224-pyrua-labtray/README.md) 提出的四槽迁移与独立落座标注要求，本记录收录 `l1.0-staged-reauth-v2` 固定版本在 A1、A2、B1、B2 四个槽位各 30 次（共 120 轮有效记账，另透明披露 2 次外部相机干扰作废）的脱敏结果，并汇总同日随后完成的 `v3`–`v4.4.2` 工程迭代与自动循环压测状态。

| 槽位 | 链路 | 全程通过 (`full`) | 续接通过 (`continue`) | 算法通过 / 记账总数 | 现场人工核验落座 | 算法假阳 (FP) |
|---|---|---:|---:|---:|---:|---:|
| A1 | `staged_reauth_v2` | 29/29 | 1/1 | 30/30 | 30/30 | 0 |
| A2 | `staged_reauth_v2` | 28/29 | 1/1 | 29/30 | 29/29 | 0 |
| B1 | `staged_reauth_v2` | 22/27 | 2/3 | 24/30 | 26/26 | 0 |
| B2 | `legacy_single_correction` | 29/30 | 0/0 | 29/30 | 29/30 | 0 |
| **合计** | **固定版本 120 轮** | **108/115** | **4/5** | **112/120** | **114/115** | **0** |

若计入 2 次因外部误关/占用第三机相机守护进程在下降前安全中止的作废记录（均为 A1），全分母为 112/122（A1 为 30/32）。所有 115 次实际下降均完成了现场人工核验，零算法假阳；启用 `z = 51 mm` 中段重授权的三槽（A1/A2/B1）达成 85/85 物理落座，唯一一次近左角压边发生在未启用中段重授权的旧链路 B2（R120），被自动落座检验拦截为真阴性。

同日下午至晚间，基于上述 8 条非通过根因冻结了 `v3`–`v4.4.2`（防静摩擦死区回拉、B2 统一并入四槽 `slot_geom` 与中段重授权、取料区宽泛化、常驻视觉服务、梯形 S 曲线提速、两段安全撤离）。该阶段属于跨版本开发验证（51 条运行记录中 41/51 算法通过，11 批 21 圈自动循环压测中 10/12 实际下发入槽通过、9 次前置格栅预演零动作拦截），尚未对最终版本 `v4.4.2` 开展新一轮固定版本 `N = 30`/槽统计验证。

## Four-slot fixed-policy study and post-v2 engineering revisions

This archive extends the [2026-12-24 LabTray review](../20261224-pyrua-labtray/README.md) with a fixed-policy, four-slot hardware run (`l1.0-staged-reauth-v2`, 30 counted attempts per slot across A1, A2, B1 and B2, plus two disclosed externally voided camera-interference aborts). Across the 120 counted attempts, 112 passed algorithmic verification (108/115 full runs, 4/5 continuations), 114/115 descents were field-verified as seated, and zero algorithmic false positives occurred. The three slots using mid-descent re-authorization at `z = 51 mm` achieved 85/85 physical seatings; the single rim contact occurred on the legacy single-correction B2 control path (R120) and was rejected by the fail-closed seating check. Subsequent same-day revisions (`v3`–`v4.4.2`) unified B2 onto the four-slot mid-descent path and added cycle-time and retreat-safety fixes, but remain multi-revision development records pending a new fixed-policy run.

[Study protocol](design.md) · [Results and limitations](result.md) · [122 de-identified records](data/verdicts.csv) · [Private source digests](logs/sources.sha256)
