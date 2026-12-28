# TrayBench · 安全审核修复（`v7.2.0`）、专项真机验证与单右臂四槽回归归档

**2026-12-28 · `v7.2.0` 审核修复批次 1–4 + D1/E3–E6 + 固定策略单右臂四槽 12/12 回归**

承接 [2026-12-26 脱敏更名与阶段 1–3 修复归档](../20261226-traybench/README.md)（回应其第 4 节提出的“尚无新固定策略单臂四槽真机回归”缺口），本记录收录 2026-12-27 至 12-28 的全部 38 条脱敏循环记录（严格拆分为修复前调试、专项故障注入、`v7.2.0` 固定策略回归三类队列）、`v7.2.0` 安全审核修复与离线回归结果、A1/A4/B3/B4 真机门禁验证，以及批次 4 首次采集的 9 阶段跟随滞后（`max_tracking_error_deg`）实测基线。

| 板块 | 核心指标 | 口径与说明 |
|---|---|---|
| 修复前开发运行（`pre_audit_v714`，7 批） | **16 / 23** 整圈完成 | 12-27 至 12-28 09:59 跨状态运行（3 次旧服务参数不兼容、2 次顶视 `anchor` 漂移拦截、2 次取料错列拦截），不与固定策略混算 |
| 安全审核修复（`v7.2.0`，批次 1–4 + D1/E3–E6） | 全量离线 **191 / 191 通过** | 含跨进程 `flock` 互斥锁、禁超时重发、悬停异常转人工、移除全部左臂路径并升至 `l3.0-safety-check-v2`、跟随误差记录、分割模式统一为 `shadow` |
| 专项安全门禁与故障注入（`fault_injection_v720`） | **A1 / A4 / B3 / B4 全部通过** | 复位途中并发请求 `tx=0` 拒绝；仅悬停通过；悬停态压测 `1.08 s` 停机且位移 `0.0°`；浏览器二次确认取消不动、确认续接入槽；B3 注入落座未确认后零运动补拍自愈并自动取回归零 |
| `v7.2.0` 固定策略四槽回归（`fixed_v720`，2 批） | **12 / 12** 整圈完成（四槽各 3/3） | `B09` 顺序 4/4 + `B10` 随机洗牌 8/8，0 自愈、0 失败；中位整圈 **58.23 s**（52.82–66.05 s），末次残差 `|dx| ≤ 0.107 mm`、`|dy| ≤ 0.106 mm`、`|dyaw| ≤ 0.101°` |
| 批次 4 跟随误差基线（12 圈，零缺失） | 9 阶段全覆盖 | 接触敏感段 `correct` `0.145°–0.238°`、`place` `0.856°–1.283°`、`place_upper` `1.529°–1.970°`；空载高速段 `carry` `26.143°–47.484°`、`approach` `75.846°–79.562°`（当前仅记录不拦截） |
| 暂缓项（批次 5） | 顶视漂移门限待重标定 | 实时顶视中位漂移已升至 `1.49–1.52 px`（高于原 `1.35 px` 门限），批次 5 恢复补丁须在检查支架并重新标定后上线 |

## TrayBench `v7.2.0` safety audit remediation, fault-injection gates & fixed-policy regression

Directly addressing the open item in the [2026-12-26 archive](../20261226-traybench/README.md) (which lacked a fixed-policy single-arm hardware run after `v7.1.4`), this record archives 38 de-identified cycles across three strictly separated cohorts logged on 27–28 December 2026: `pre_audit_v714` (`16/23` completed), `fault_injection_v720` (`B08`/`B11`/`B12` targeted gate checks), and `fixed_v720` (**`12/12` completed** across A1–B2, 3/3 per slot, 0 self-heals, median `58.23 s`). Under **`v7.2.0`** (audit Batches 1–4, `shadow` segmentation mode, and documentation/TTL fixes), all **191/191** offline tests pass, right-arm exclusive `flock` locking (A1), hover-only execution (A4), hover-abort human handover with browser confirmation dialog (B4), and post-release `SEATING_UNCONFIRMED` static-retry healing into automatic return-and-zero (B3) are verified on hardware, and phase-wise `max_tracking_error_deg` baselines are recorded across all 12 cycles (record-only; no online threshold gate yet). The top-camera drift gate restoration (Batch 5: `1.35 / 1.65 px`) remains intentionally deferred until the camera mount is inspected and re-calibrated (`1.49–1.52 px` observed on 28 December).

[Study & audit protocol](design.md) · [Results and limitations](result.md) · [38 de-identified stress-loop records](data/verdicts.csv) · [Private source digests](logs/sources.sha256)
