# PyRUA-LabTray · 透明托盘入槽

**2026-12-24 · 冻结版本 `l0-b2-22-a2-7-20261224`**

同一张工作台上有四个槽位。机械臂抓起透明托盘，在目标槽上方用多视角图像校正位置，放下后再由顶视和侧视图像检查落座。冻结日志收录了 B2 和 A2 两个槽位的 38 条记录。

| 槽位 | 从取盘开始的全程任务 | 从持盘悬停续接 | 记录范围 |
|---|---:|---:|---|
| B2 | 21/21 | 1/1 | 12 月 23 日选定的连续成功窗口 |
| A2 | 8/14 | 0/2 | 跨多个调试版本，包含末段垂直补偿策略的 7/7 |
| A1、B1 | 无记录 | 无记录 | 无法评价 |

分数表示冻结日志中通过判定的次数与记录数。A2 旧汇总只显示了 8/9，遗漏 7 条未通过记录。其中一次托盘架在挡边上，现场复核纠正了原先的成功判定。仅凭这些记录无法确认每次托盘四角都已落座，也无法评估四槽泛化能力。

## Transparent tray placement

The frozen log contains 38 records. The original summary included only 31. All seven omitted records were unsuccessful A2 attempts. The final seven A2 passes are already included in the 14 full runs. The review separates full runs from continuations and preserves the original summary's inclusion flags.

[Review protocol](design.md) · [Results and limitations](result.md) · [38 de-identified records](data/verdicts.csv) · [Private source digests](logs/sources.sha256)
