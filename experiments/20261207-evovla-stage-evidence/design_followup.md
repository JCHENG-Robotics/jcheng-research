# MVE-1 follow-up design — spatial control vs temporal increment

> Status: **pre-registered follow-up; offline replay only.** Date: 2026-12-07.
> Base: the original [design.md](design.md) and result snapshot
> [result.md](result.md) at commit `1cfd999` are unchanged. This file adds the
> invalid-input rules, the three-group split and the next collection design.
> No robot, camera, DDS, serial or motion is used.

## 1. Why the follow-up

The original comparison was A (command completion), B (the existing
single-measurement geometric verdict) and C (B + temporal evidence). The
independent review of the first result found that **spatial evidence alone**
(B + lateral offset + post-release object–target association) reproduced every
C verdict on the six historical episodes. The original C therefore conflated two
different additions. This follow-up separates them, so the temporal increment is
measured against the correct control.

The second finding is a validation gap. The original C could return `success`
when:

1. the depth measurement had no `dy_mm`;
2. `dy_mm` was `NaN`;
3. `window_span_ms` was negative.

In all three cases the missing/non-finite/negative value bypassed a comparison
and the remaining checks passed. These are invalid-input paths, not evidence of
a seated tray.

## 2. Groups

All groups consume the same frozen episode manifests. No group sees the
ground-truth label.

### A — command completion (unchanged)

`command_outcome == "COMPLETED"` → `success`; otherwise `unknown`.

### B — original single-point geometric verdict (unchanged)

The `verification.verify_insertion` v0.2.0 depth and side-contour branches. B is
height-only in depth mode and reports `lateral_assessed: false`. It returns
`unknown` when no post-release measurement exists.

### S — B+spatial

S keeps B's measurement, thresholds and output classes. It adds the lateral and
object–target evidence that the existing code already exposes:

1. **Post-release association.** A source-valid `outside_target` association is
   a failure. A source-valid `inside_target` association can confirm a B
   success. An ambiguous association is `unknown`.
2. **Lateral offset.** In depth mode, `dy_mm` must be present and finite. A
   finite `|dy| > 3.0 mm` (the existing `side_depth.compare` bound) is a
   failure. Missing or non-finite `dy` is `unknown` — **not** success.
3. **Over-insertion / rim block.** If B is unknown because the depth is above the
   expected seated depth by more than the tolerance, and the object and target
   are present, S returns `failure` (`rim_blocked_over_insertion`).
4. **No upgrade.** S never upgrades a B `unknown` to `success` on a single image.

S shares its spatial rules, thresholds (`|dy| ≤ 3.0 mm`, width `100–140 mm`) and
observation sources with the temporal group. The object–target association is
the same `after_release` observation in both groups.

### T — B+spatial+temporal

T starts from S's verdict. It only changes an S `success`; it never upgrades an
S `failure` or `unknown`.

1. **Window validity (T1).** At least two frames; `window_span_ms` present,
   finite, `≥ 0` and `≤ 2000 ms`; bottom values finite; frame-to-frame range
   `≤ 1.0 mm`; reported `bottom_sigma_mm ≤ 1.0 mm`. A coherent move above the
   seated bound in the last frame is a **rebound failure**; an incoherent range
   is `unknown`.
2. **Timestamp validity (T2).** `timestamp_class` is `captured` or `derived`;
   the observation is after release. `absent` is `unknown`.
3. **Invalidation (T3).** Object present, target visible, no scene-reference
   shift and no mask fragmentation. Any failure → `unknown`.

The window span is the **duration of the evidence frames themselves**. It is
not the elapsed time from release. The two quantities are reported separately in
the result.

## 3. Invalid-input rules

The depth-mode success path requires:

- `dy_mm` exists and is finite; missing → `lateral_missing`; non-finite →
  `lateral_non_finite`;
- `window_span_ms` exists, is finite and is non-negative; missing →
  `window_span_missing`; non-finite → `window_span_non_finite`; negative →
  `window_span_negative`;
- the frames and bottom values are finite; otherwise `window_frames_non_finite`
  or `window_values_non_finite`;
- `frames ≥ 2`, `window_span_ms ≤ 2000`, `bottom_sigma_mm ≤ 1.0 mm`.

These anomalies return `unknown` when there is **no other valid failure
evidence**. A valid lateral over-threshold (`|dy| > 3.0 mm`), a source-valid
`outside_target` association or a coherent rebound remains a failure. The normal
seated path remains a success.

## 4. Metrics and attribution

For each group, report:

- false advance: `success` on GT-negative / GT-negative, numerator and
  denominator;
- true-success recall: `success` on GT-positive / GT-positive; with zero
  positives this is `0/0` and **NOT_ESTIMABLE**;
- decision coverage: `(success + failure) / assessable`;
- negative coverage: `(success + failure) on GT-negative / GT-negative`;
- unknown rate: `unknown / assessable`;
- latency p50/p95, with `n` and missingness.

Each historical episode is reported with the A, B, S and T verdicts, the reason
code and `changed_by`: `spatial` if B≠S, `temporal` if S≠T, `none` otherwise.
The constructed cases are reported separately with the same attribution.

The formal conclusion remains `inconclusive` for the real episodes: the frozen
set has no positive and no independent label. The follow-up does not change the
frozen episodes or the original result; it reuses them.

## 5. Next collection design

The collection is specified in [collection_design.md](collection_design.md). It
is a design, not an execution. It requires a separate, explicit, per-session
operator authorization and does not authorize motion from this repository.

## 6. What would falsify the split

- S fails to reproduce the original C verdicts on the historical six.
- T changes a historical verdict that S already decides, without a valid
  temporal reason.
- The invalid-input fixes turn a valid seated case into `unknown` or a valid
  lateral failure into `unknown`.
- The temporal group only wins by abstaining on S false advances.

## 7. Boundary

Offline replay, constructed/simulated state logic and documentation only. No
hardware, DDS, device or motion. The original frozen set, original result and
commit history are preserved.
