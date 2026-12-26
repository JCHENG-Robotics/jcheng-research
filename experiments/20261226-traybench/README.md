# TrayBench · 脱敏更名、三阶段工程与视觉修复及压测归档

**2026-12-26 · `v5.0`–`v7.1.3` 迭代压测 + `v7.1.4` 阶段 1–3 工程与视觉修复**

承接 [2026-12-25 四槽固定策略归档](../20261225-traybench/README.md)（原归档目录已同步更名为 `traybench`），本记录收录 2026-12-26 完成的系统脱敏更名（`TrayBench`）、当日 15 批 61 圈自动循环压测的脱敏统计，以及随后落地的阶段 1–3 核心工程与视觉修复的离线复核证据。

| 板块 | 核心指标 | 口径与说明 |
|---|---|---|
| 当日自动循环压测（`v5.0`–`v7.1.3` 跨版本） | **47/61** 整圈完成（15 批） | 单批连续通过最高 **26/27**（中位单圈 56.36 s）与 **9/9**（中位 57.77 s）；6 次前置预演零动作拦截、3 次中段拦截、1 次落座未确认、4 次其他中止 |
| 阶段 1–2 工程地基修复（`v7.1.4`） | 故障码解析 / `cycle_id` 追溯 / 静态补拍 / 配置驱动 | 消除 `"0000"` 假故障报警、禁止按槽号跨次捞取旧取料角、异常终态必落盘、补拍缺参数不再 HTTP 500、110×74 mm 配置端到端生效 |
| 阶段 3 视觉修复：A2 侧视壁窗居中 | **dev 48/48（0 FP） · blind 24/24（0 FP）** | 盲测 A2 正样本由 1/6（sdy −1.74~−2.53 mm）恢复至 **6/6**（−1.14~+0.73 mm），23 组负样本 138 帧对保持 0 误报 |
| 阶段 3 双目独立校验（Leave-Third-Out） | 4 槽 × 2 高度跨机实测 | 替代原模型反投自验；实测 `B1` 0.92–1.38 px，暴露 `B2 mid` 存在 **8.60 px / ΔZ = −2.506 mm** 跨机分歧 |
| 阶段 3 最后 2 mm 抗毛刺与截断分类 | 3 段真实序列重跑 | `a2-run1-1609` 归类平稳下落，`b2-run1-1629` 识别为夹爪未撤离截断，`a2-run2-1620` 滤除静止期 2.74 mm 单帧毛刺后仍保留 1.24 mm 持续偏移待实机核查 |
| 全量离线回归套件 | **147 / 147 通过** | 根目录与 `simulation/` 双路径一致，0 失败，含 12 项新增阶段 1–3 回归用例 |

## TrayBench rename, three-stage engineering & vision fixes, and stress-loop archive

Extending the [2026-12-25 four-slot study](../20261225-traybench/README.md) (renamed alongside [2026-12-24](../20261224-traybench/README.md) to reflect the project-wide rename to **TrayBench**), this record archives 61 de-identified automated stress-loop cycles logged across 15 multi-revision batches on 26 December 2026 (47/61 completed full pick-place-verify-return-zero cycles, peaking at 26/27 in batch `B13` with 56.36 s median cycle time), followed by three stages of offline-verified engineering and perception fixes (`v7.1.4`): unified fault-code parsing, `cycle_id`/`parent_attempt_id` lineage, terminal-row logging on exceptions, structured seating-API/config fixes, leave-third-camera-out independent stereo verification, ref-centered A2 side-wall search (recovering blind benchmark TP to 24/24 while preserving 0/138 FP and 48/48 dev TP with 0/228 FP), and last-2mm anti-spike/truncation classification. All 147 offline regression tests pass from both repository root and `simulation/`. A new fixed-policy hardware run on `v7.1.4` has not yet been executed.

[Study & audit protocol](design.md) · [Results and limitations](result.md) · [61 de-identified stress-loop records](data/verdicts.csv) · [Private source digests](logs/sources.sha256)
