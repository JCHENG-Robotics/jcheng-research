# OCU-B01 experiment design — cross-episode historical retrieval

> Status: run (2026-12-06). Protocol frozen in
> `data/protocol.json` before the test evaluation; this design record mirrors
> it. Offline historical data only; no robot, DDS or device.

## Hypothesis

**H1 (narrow).** A state retrieved from other episodes predicts a future
commanded action better than carrying the current command forward.

**Null.** Zero-order hold (ZOH) is at least as accurate on the held-out
episodes.

## Data

| Item | Value |
|---|---|
| Dataset | `own-real-piper_x-20261129-000004` |
| Fingerprint | recorded in `data/results.json` |
| Episodes / frames | 51 / 25,541 |
| State / action | 7-D, 6 arm joints in rad + gripper in m |
| Truth | measured, `bus_read` |
| Session / device / scene | 1 / 1 / 1 |
| Outcome labels | `unknown` for every episode |
| Phase labels | none |

## Split

- Episode-grouped 70/15/15; split seed 20261206.
- Frames are never assigned individually.
- 36 train / 8 validation / 7 test.
- Near-duplicate grouping is available for other runs; the primary split uses
  episode groups because the PiPER corpus has no cross-session structure.
- Session- and scene-held-out splits are NOT_APPLICABLE.

## Variables

- Independent: predictor (retrieval with frozen `k`, ZOH, train mean).
- Controlled: dataset fingerprint, split manifest, query stride 5, index stride
  2, horizons 1 and 8, training subsample size (80% for the seed runs).
- Random: the 80% training subsample, seeds 0–2. The split seed is fixed.

## Metrics

- Primary: mean arm MAE in radians over the six arm joints, averaged per
  episode then across test episodes.
- Secondary: gripper MAE in metres, per-horizon MAE, data-scale curve.
- Uncertainty: 10,000-draw episode bootstrap; paired episode delta
  (retrieval − ZOH) with a 95% CI.

## Analysis plan

1. Select `k` on validation only from {1, 3, 5, 9}, minimising the mean arm MAE
   over horizons 1 and 8.
2. Freeze `k`; evaluate the test split once for seeds 0–2.
3. Report mean ± standard deviation over seeds and the paired CI on seed 0.
4. Report a 10/20/36-episode data-scale curve at seed 0.
5. Report a time-block split as a robustness check, not a second primary test.
6. Do not tune on test. A wider `k` grid is a new protocol.

## Success / failure criteria

- **Supported:** retrieval arm MAE lower than ZOH with a paired 95% CI excluding
  zero, at both horizons, in the same direction.
- **Not supported:** any other outcome, including a win at one horizon only.
- A negative result is reported as the finding.

## Compute and cost

- CPU only; no GPU, no cloud, no paid service.
- Runtime: seconds to a few minutes; data stays local.
- No dataset or weight is copied into the repository.

## Threats to validity

- Seven test episodes make the episode bootstrap coarse.
- One operator session: episode exchangeability overstates independence.
- Commands are near piecewise constant at 30 fps, which structurally favours
  ZOH at short horizons.
- Absolute-action prediction is one of several possible experience uses.
- `k` selected at the grid boundary (9).

## Rollback

The experiment adds no runtime path. Reverting the branch removes the analysis
module, script and evidence; the dataset is untouched.
