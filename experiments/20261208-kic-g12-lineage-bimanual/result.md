# KIC G1.2 — image lineage, bimanual identity and solver robustness: result

- **Date:** 2026-12-08
- **Status:** G1.2 evidence closure PASS; G2 offline readiness PARTIAL; K1 PASS;
  K2/K3 BLOCKED; physical calibration NO
- **Safety:** `REAL-ROBOT SAFETY VERIFIED = NO`,
  `FUNCTIONAL SAFETY CERTIFIED = NO`, `DEPLOYMENT READY = NO`

[Version-pinned evidence, checksums and reproduction commands](evidence.md)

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
| Sample top-camera PNG-vs-raw hashes | 51 / 51 |
| Duplicate camera counts | top 381, left wrist 242 |

The static state sequence is exact. The native timeline is re-timed and
compressed by **19.53 s** total (max 0.93 s per episode). Five unique-state drops
occur during gripper motion. The seven-coordinate jump norm has a p95 of
0.01694 and maximum of 0.03615, versus a baseline median of 0.01446. This
descriptive norm mixes radians and metres. The kept state sequence matches
in order, and re-timing compresses the training sequence.

## 2. Bimanual 14-D identity is partial

- `1119`: both arms active.
- `1123-50`: right arm inactive (max σ 0.012 vs 38.06 left).
- `1124-100`: right arm partially active (17.02 vs 40.14 left).
- Per-arm FK: zero firmware-limit violations under the inferred mapping.
- Left/right identity: AMBIGUOUS; block swap changes model-frame wrist positions
  by 0.188–0.201 m on average across the three datasets.
- The defined +10 mm X and +1° Z model-base perturbation changes relative
  translation by 9.90–10.55 mm on average across the three datasets.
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

Grades apply to each claim in its stated scope.

| Claim | Status | Grade and basis |
|---|---|---|
| 586 reference drops match the duplicate-image rule | **SUPPORTED** | **S**, reference videos and per-drop paired hashes |
| The reference kept state sequence matches exactly | **SUPPORTED** | **S**, 51 episode sequence comparisons |
| The reference native training timeline is compressed | **SUPPORTED** | **S**, raw and native timestamps |
| The 94 unique-state drops are attributed to dedup in the reference capture | **SUPPORTED** | **S**, paired image hashes and canonical comparison |
| The three 14-D recordings differ in second-block activity | **SUPPORTED** | **S**, sampled recorded joint values |
| Each block admits firmware-limit-compatible FK under the recorder hypothesis | **INFERRED** | **C**, per-arm FK depends on the inferred recording semantics |
| Physical left/right assignment is known | **AMBIGUOUS** | **D**, no independent physical arm identity |
| Physical inter-arm extrinsic is known | **NO / UNKNOWN** | **D**, model-identity and perturbation outcomes only |
| The solver recovers identifiable synthetic parameters | **SUPPORTED** | **S**, scoped to the named synthetic experiments and held-out poses |
| Covariance is physically calibrated | **UNVERIFIED** | **D**, physical coverage unmeasured |
| No admissible historical K2 pose was found in the inspected files | **BLOCKED** | **B**, artifact inventory and admissibility audit |
| Arbitrary-state runtime is blocked in the probed Gazebo setup | **BLOCKED** | **S**, scoped to the observed Gazebo 8.15.0 interfaces |
| Read-only Studio CLI/API responds to supplied evidence | **AVAILABLE** | **S**, offline CLI/API and fail-closed FK tests |
| The Studio product UI is integrated | **PENDING** | **D**, product integration still pending |
| Mixed-DOF model/adapter FK works in the tested fixtures | **SUPPORTED** | **S**, synthetic mixed-joint test and local Gate-2 model when available |
| Second robot physical portability is verified | **UNVERIFIED** | **D**, physical portability unmeasured |
| Physical calibration was performed | **NO** | **D** for any physical accuracy claim, all work offline |

## 8. Final status

| Item | Status |
|---|---|
| G1/G1.1 integration | PARTIAL |
| Post-merge regression | PASS for merged simulation/learning/benchmark/ops scope; open PRs verified separately |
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
