# KIC G1.1 / G2 readiness — result

- **Date:** 2026-12-08
- **Status:** G1.1 evidence closure PASS; G2 offline readiness PARTIAL; K2/K3
  BLOCKED; physical calibration NO
- **Safety:** `REAL-ROBOT SAFETY VERIFIED = NO`, `FUNCTIONAL SAFETY CERTIFIED =
  NO`, `DEPLOYMENT READY = NO`

## 1. RQ1 — the 94 residual states are dedup, not mapping error

The canonical native state sequence is an exact ordered subsequence of the
mapped reference raw sequence:

- 25,541 / 25,541 native states matched in order;
- **0** native states unmatched;
- **0.0** maximum matched absolute residual;
- 586 skipped raw frames, exactly the documented image dedup;
- 492 skipped frames have a duplicated state; **94** have a unique state.

The 94 are dropped frames, not conversion defects. Their nearest native states
median signed difference is 0.000 for every joint; the largest nearest-neighbour
distance is 0.0149 rad (J5). This corrects the G1 five-decimal "residual" label.

## 2. RQ2 — inventory and semantics

Ten datasets were found: one canonical SI, one verified raw mapping, eight
raw datasets with INFERRED/UNKNOWN semantics. The 14-D bimanual
`1119`/`1123-50`/`1124-100` are not audited for units/signs/zeros and must not
be merged with 7-D single-arm data. The `1127` merged/backup sets overlap and
are not independent.

## 3. RQ3 — historical impact

- DTC's `1127-20` degrees/mm claim is **SUPERSEDED**.
- `dtc_ums1127_events.py` `release_state_deg` is raw normalized, not degrees:
  **AFFECTED**.
- The release station cluster survives after mapping: physical-degree median
  `[2.014, 85.855, −83.479, 84.416, 0.000, 15.949]`, RMS 1.15–7.24°.
- No DTC file was edited; correction is recorded in the KIC impact report.
- `own-real` importer is POTENTIALLY_AFFECTED if applied to 1127-20 without the
  inverted gripper profile.
- No training config/checkpoint using 1127-20 was found.

## 4. RQ4 — synthetic calibration and gauge

| Case | Rank | Condition | Max error |
|---|---:|---:|---:|
| identifiable fixed base | 9 | 45.9 | 4.9e−4 |
| base/TCP full orientation | 12 | 74.5 | 6.6e−4 |
| base/TCP fixed pose | 6 | 6.1e15 | 0.127 |
| outlier robust (3/32) | 9 | 50.2 | 3.4e−4 |
| poor excitation | 6 | 3.6e4 | 0.024 |
| sign search | — | — | positive mask wins |

A fixed orientation leaves base/TCP gauge-coupled; orientation diversity
separates them. The solver does not claim a 9/12-parameter calibration when
rank is deficient.

## 5. RQ5 — observation protocol

| Protocol | Rank | Max parameter σ |
|---|---:|---:|
| minimal 6 poses | 9 | 22.8 mm |
| standard 20 poses | 9 | 2.5 mm |
| high-confidence 50 poses | 9 | 0.47 mm |
| position-only | 8 | not identifiable |
| orientation-only | 4 | not identifiable |

Full 6D pose is mandatory. Minimal is screening only; standard is the minimum
candidate for a bounded physical study; high-confidence is for held-out
validation. This is protocol readiness, not physical calibration.

## 6. RQ6 — Gazebo runtime

The server exposes `/world/kic/set_pose` with request type `gz.msgs.Pose` and
`set_physics`, but **no joint-state setter service or joint command topic**.
Bullet Featherstone logs that it does not create mimic constraints. Gazebo
arbitrary-state runtime is **BLOCKED**, reproducibly. SDFormat conversion and
zero-state runtime remain separate PASS results from G1.

## 7. Claim ledger

Grades follow the research `AGENTS.md` §9 scale: **S** exact deterministic
computation on committed data / source text, **A** model-internal or
single-engine observation, **C** synthetic or assumption-dependent result,
**D** not tested. The engine labels (L1/L2/L4) and accuracy levels A–D describe
different things and are not evidence grades.

| Claim | Status | Grade |
|---|---|---|
| The 94 reference residuals are mapping errors | **NOT SUPPORTED** | S |
| The 94 are unique-state dedup drops | **SUPPORTED** | S |
| DTC 1127-20 arm columns are degrees | **NOT SUPPORTED / SUPERSEDED** | S |
| The DTC release cluster survives unit correction | **SUPPORTED** | A |
| Joint signs are uniquely identified | **NOT SUPPORTED** | A |
| Zero offsets are uniquely identified | **NOT SUPPORTED** | A |
| TCP is uniquely identified | **NOT SUPPORTED** | A |
| Synthetic calibration recovers identifiable parameters | **SUPPORTED UNDER SYNTHETIC ASSUMPTIONS** | C |
| Full 6D observation is required for G2 | **SUPPORTED (synthetic information)** | C |
| Gazebo arbitrary-state runtime is verified | **NO / BLOCKED** | B |
| K1 historical reconstruction passes | **SUPPORTED** | S |
| K2 independent pose passes | **NO / BLOCKED** | D |
| K3 command replay passes | **NO / BLOCKED** | D |
| Physical calibration is complete | **NO** | D |

## 8. Final status

| Item | Status |
|---|---|
| G1.1 EVIDENCE CLOSURE | PASS |
| G2 OFFLINE READINESS | PARTIAL |
| K1 | PASS |
| K2 | BLOCKED |
| K3 | BLOCKED |
| PHYSICAL KINEMATIC CALIBRATION | NO |
| GENERALIZED INFRASTRUCTURE | VERIFIED SCOPE (PiPER X + synthetic adapter logic) |
| POST-MERGE REGRESSION | NOT RUN |

## 9. Remaining blockers

Recorder manifest/calibration for 1127-20; independent 6D pose set; physical
TCP and gripper gap/direction; Gazebo joint setter; hardware authorization and
separate safety review.
