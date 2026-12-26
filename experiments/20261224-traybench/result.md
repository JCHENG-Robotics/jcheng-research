# What the frozen tray log shows

**The saved summary omitted seven of the 16 A2 attempts.** It showed eight passes in nine full runs and no continuations. Including all A2 entries gives eight passes in 14 full runs and zero in two continuations. All seven omitted rows were unsuccessful.

## Recount by starting condition

The groups below partition the [38 records](data/verdicts.csv). Every row contributes to one group.

| Window | Mode | Records | Pass | Abort | Motion completed without a seating pass |
|---|---|---:|---:|---:|---:|
| B2 selected window | Full | 21 | 21 | 0 | 0 |
| B2 selected window | Continue | 1 | 1 | 0 | 0 |
| A2 earlier revisions | Full | 7 | 1 | 5 | 1 |
| A2 earlier revisions | Continue | 2 | 0 | 1 | 1 |
| A2 final vertical compensation window | Full | 7 | 7 | 0 | 0 |

The summary routine skipped records marked as hidden before counting attempts. Filtering to `in_summary=yes` reproduces the saved 31 records and 30 passes. The excluded rows are R23–R26 and R28–R30. Five were full runs and two were continuations. R31, an abort, remained visible.

## Two completed motions without a seating pass

- **R24, A2 continuation.** The initial visual check reported success. The field review recorded that the tray rested on the rim. The frozen record carries the corrected unsuccessful verdict. This review used that correction and did not independently relabel the image.
- **R25, A2 full run.** Motion completed, but the visual check could not confirm seating. The physical outcome remains unresolved.

## Limits of the evidence

The selected B2 window recorded 22/22 passes across 21 complete pickup sequences and one continuation. Its first two entries were backfilled. Each B2 row stores one observation before correction. Those measurements cannot establish the final alignment error.

The seven consecutive A2 passes occurred at the end of development. The strategy and verification logic changed over time. The frozen checker could accept a missing geometry verdict when both image checks passed. The log cannot identify which runs, if any, followed that path. A recorded pass alone cannot establish four-corner seating or continuous grasp retention.

The archive contains no A1 or B1 attempts. A future test of transfer would need a fixed strategy, a complete attempt log and independent post-release seating labels for each slot.
