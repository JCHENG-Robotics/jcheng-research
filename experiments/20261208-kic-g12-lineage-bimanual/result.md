# KIC G1.2 — image lineage, bimanual identity and solver robustness: result

- **Date:** 2026-12-08
- **Status:** G1.2 evidence closure PASS; G2 offline readiness PARTIAL; K1 PASS;
  K2/K3 BLOCKED; physical calibration NO
- **Safety:** `REAL-ROBOT SAFETY VERIFIED = NO`,
  `FUNCTIONAL SAFETY CERTIFIED = NO`, `DEPLOYMENT READY = NO`

## 1. Image-level dedup is reproduced

Decoded the actual reference videos and applied the importer's
consecutive-frame duplicate rule with decoded-pixel SHA-256:

| Quantity | Result |
|---|---:|
| Raw frames | 26,127 |
| Kept | 25,541 |
| Dropped | 586 |
| Duplicate-state drops | 492 |
| Unique-state drops | 94 |
| Episode kept-count matches | 51 / 51 |
| Episode state-sequence matches | 51 / 51 |
| Sample PNG-vs-raw hash | match |
| Duplicate camera counts | top 381, left wrist 242 |

The static state sequence is exact. The native timeline is re-timed and
compressed by **19.53 s** total (max 0.93 s per episode). Five unique-state drops
occur during gripper motion; state jumps across unique drops are below the
baseline one-frame step. This is a **temporal training-data bias**, not a
kinematic mapping error.

## 2. Bimanual 14-D identity is partial

- `1119`: both arms active.
- `1123-50`: right arm inactive (max σ 0.012 vs 38.06 left).
- `1124-100`: right arm partially active (17.02 vs 40.14 left).
- Per-arm FK: zero firmware-limit violations under the inferred mapping.
- Left/right identity: AMBIGUOUS; block swap changes wrist positions by
  0.50–0.77 m mean.
- Inter-arm extrinsic: UNKNOWN; model-default identity relative pose spans up
  to ~0.45 m / 2.5 rad.
- Synchronization: shared 14-D row only; hardware sync UNKNOWN.
- Handover semantics: UNKNOWN.
- Bimanual canonical reconstruction: PARTIAL; relative pose NOT VERIFIED.

## 3. Solver validation is per-unit and synthetic

10 trials at 2e−4 m / 2e−4 rad:

| Parameter | Mean abs | Max abs | P95 abs |
|---|---:|---:|---:|
| Joint zero offset (rad) | 2.85e−4 | 1.48e−3 | 9.89e−4 |
| TCP offset (m) | 9.43e−5 | 2.79e−4 | 2.04e−4 |

- Covariance coverage: 0.778 / 0.989 / 1.000 at 1/2/3σ (90 samples).
- Multi-start spread: 2.62e−6 rad / 3.67e−7 m; consistent.
- Huber/soft_l1 handle 5/32 outliers; linear does not.
- Held-out: 0.402 mm / 0.373 mrad RMSE.
- Fixed-pose base/TCP: rank 6, condition 6.1e15; full orientation rank 12,
  condition 74.5.
- Historical stacked position-only base/TCP rank 11 over 200 poses.

The old `4.9e−4` is not a metre error; a mixed-unit maximum is not an accuracy
claim.

## 4. Independent observation recovery

No existing calibration provides a synchronized independent 6D end-effector
pose for 1127-20. The 2026-11-30 cell/top/wrist/TCP-150 mm calibration is
session-specific; tray-pose data has no robot states; 1127-20 videos have no
session calibration. The 150 mm TCP is a physical candidate, not K2 evidence.

**K2 BLOCKED.** K2 protocol readiness PASS.

## 5. Gazebo runtime

Gazebo 8.15.0 exposes no joint setter service/topic; `/world/kic/set_pose` is
`gz.msgs.Pose`; Bullet Featherstone does not create mimic constraints.
Arbitrary-state runtime **BLOCKED**. SDFormat conversion remains a separate
conversion result.

## 6. Studio and portability

- Read-only diagnostic CLI/API ready; no Studio production motion code changed.
- Contract/FK tested with a synthetic mixed-DOF revolute+prismatic model; the
  real Gate-2 2-DOF model test runs when `xacro` is available.
- No second physical robot is claimed.

## 7. Claim ledger

| Claim | Status |
|---|---|
| 586-frame dedup is reproduced from actual images | **SUPPORTED** |
| Static kinematic states are exact | **SUPPORTED** |
| Native training timeline is compressed | **SUPPORTED** |
| 94 unique-state drops are mapping errors | **NOT SUPPORTED** |
| Left/right bimanual identity is verified | **NOT SUPPORTED** |
| Inter-arm extrinsic is verified | **NO / UNKNOWN** |
| Calibration solver recovers identifiable synthetic parameters | **SUPPORTED UNDER SYNTHETIC ASSUMPTIONS** |
| Covariance is physically calibrated | **NOT SUPPORTED** |
| Independent historical K2 pose exists | **NO** |
| Gazebo arbitrary-state runtime is verified | **NO / BLOCKED** |
| Studio diagnostic UI is integrated | **NO; CLI/API ready** |
| Cross-robot support is physically verified | **NO; synthetic/adapter scope only** |
| Physical calibration is complete | **NO** |

## 8. Final status

| Item | Status |
|---|---|
| G1/G1.1 integration | PARTIAL |
| Post-merge regression | PASS for merged learning/benchmark/ops; NOT RUN for open KIC |
| Historical dataset coverage | 10/10 inventoried; 1 raw verified; 8 inferred/unknown |
| Historical lineage | PASS (image-level) |
| Bimanual reconstruction | PARTIAL |
| Bimanual extrinsic | NOT VERIFIED |
| Solver robustness | PASS (synthetic) |
| Independent observation | BLOCKED |
| Gazebo runtime | BLOCKED |
| Studio diagnostic | PARTIAL (CLI/API ready) |
| Cross-robot portability | PARTIAL |
| K1 | PASS |
| K2 | BLOCKED |
| K3 | BLOCKED |
| G2 offline readiness | PARTIAL |
| Physical calibration | NO |
