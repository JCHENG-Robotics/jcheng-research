# OCU-B01 result — cross-episode historical retrieval

> Run 2026-12-06. Offline historical data, one operator session. No robot, DDS
> or device. Evidence grade **S** for the measured numbers (reproduced on this
> system); the scope is narrow.

## Outcome

**H1 is not supported.** Zero-order hold is substantially better than
cross-episode nearest-state retrieval at both horizons.

| Horizon | Retrieval arm MAE | ZOH arm MAE | Train mean | Paired delta (95% CI) |
|---:|---:|---:|---:|---|
| 1 frame | 0.1306 ± 0.0108 rad | **0.0069 ± 0.0000 rad** | 0.3730 rad | +0.1160 [+0.0650, +0.1744] |
| 8 frames | 0.1612 ± 0.0105 rad | **0.0527 ± 0.0000 rad** | 0.3715 rad | +0.1004 [+0.0432, +0.1672] |

Gripper MAE (metres): h1 retrieval 0.0082 vs ZOH 0.0005; h8 retrieval 0.0131 vs
ZOH 0.0044.

Data scale (seed 0, arm MAE at h1): retrieval 0.1706 / 0.1677 / 0.1218 at
10 / 20 / 36 training episodes; ZOH 0.0069 at all sizes. The time-block split
gives the same direction (retrieval 0.0770 vs ZOH 0.0068 at h1).

## Validation selection

| k | Mean arm MAE over h1+h8 (validation) |
|---:|---:|
| 1 | 0.1153 |
| 3 | 0.1083 |
| 5 | 0.1056 |
| 9 | **0.1013** |

`k = 9` was frozen before the test evaluation. It is at the grid boundary; that
is recorded as a limitation, not corrected after seeing test.

## Interpretation

At 30 fps the commanded action is nearly piecewise constant, so carrying the
current command is a strong short-horizon predictor. A similar proprioceptive
state across episodes does not imply a similar future absolute command; the
episode's phase and task context dominate. The negative result falsifies this
retrieval formulation, not the general value of historical experience.

## Evidence grades

| Claim | Grade | Basis |
|---|---|---|
| ZOH beats retrieval at h1 and h8 on this split | S | measured locally, 3 seeds, paired episode CI |
| Retrieval is worse at 10/20/36 training episodes | S | measured locally, one seed |
| Time-block split shows the same direction | S | measured locally, one split |
| Failure prediction would improve with failure data | D | not tested; no failure labels |
| Phase recognition would improve with vision | D | not tested; no phase labels |
| Cross-device transfer is effective | D | not tested; one device locally |

## Negative-result handling

No test-set tuning was performed to reverse the result. The protocol amendment
(split allocator correction) is recorded in the design and the learning-repo
document; it changed group membership, not the model or metrics.

## Reproduction

See `../../reports/20261206-ocu-reproducibility.md` and the source repository
command in `jcheng-learning/docs/ocu/B01-HISTORICAL-RETRIEVAL.md`.

## Artifacts

- `data/protocol.json`
- `data/split-episode.json`, `data/split-time-block.json`
- `data/results.json`
- `data/dataset-inventory.json`, `data/dataset-quality-summary.json`
- source: `jcheng-learning` commit `997320d34aded8f6bb9fb00d0f253a6f7c411f47`
