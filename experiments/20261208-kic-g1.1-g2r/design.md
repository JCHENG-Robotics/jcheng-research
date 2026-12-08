# KIC G1.1 / G2 readiness — research design

- **Date:** 2026-12-08
- **Task:** `TASK-KIC-20261208-G1.1-G2R`
- **Status:** executed offline; no real robot, device or motion
- **Predecessor:** [KIC G1 experiment](../20261208-kic-kinematic-identity/result.md)
- **Engineering report:** `jcheng-simulation/KIC-G1.1-REPORT.md`

## 1. Questions

- **RQ1** Is the 94-state reference residual a mapping error, a rounding
  artifact, or a data-lineage/dedup effect?
- **RQ2** What is the full accessible PiPER X dataset inventory and which
  semantics are verified vs inferred vs unknown?
- **RQ3** Which historical experiments were affected by the DTC degree
  assumption, and what survives revalidation?
- **RQ4** What calibration parameters can be recovered synthetically, and what
  gauge freedoms remain?
- **RQ5** What independent observation protocol is required for G2, and can
  synthetic observability distinguish the candidate protocols?
- **RQ6** Can Gazebo runtime be verified, or is the blocker reproducible?

## 2. Data and boundaries

- Reference raw capture and canonical native dataset (read-only).
- `1127-20` (read-only; mapping INFERRED).
- DTC-CRM evidence (read-only; no branch edits).
- Synthetic calibration/observation experiments, labelled synthetic.
- No hardware, CAN, serial, robot DDS or motion.

## 3. Methods

1. **Residual analysis:** ordered subsequence alignment of mapped raw states to
   native states; classify skipped frames by state uniqueness; per-joint
   statistics and episode/run clustering.
2. **Inventory:** metadata/state-column audit of ten accessible datasets with
   explicit UNKNOWN status and fingerprints.
3. **Impact:** artifact search, correction/supersession record, revalidation of
   the DTC release cluster in physical degrees.
4. **Contract:** candidate canonical state schema with limit layers, gripper
   quantities, frame/TCP semantics, golden fixture and invalid-input tests.
5. **Calibration:** Levenberg–Marquardt least squares with robust loss,
   numerical rank, covariance/correlation, sign search, synthetic recovery,
   gauge and outlier cases.
6. **Observation design:** weighted information matrix for 9 parameters across
   6/20/50-pose protocols and position/orientation-only ablations.
7. **Gazebo probe:** isolated server; enumerate services/topics; check for a
   joint setter; record `set_pose` type and mimic constraint warning.

## 4. Acceptance criteria

| Gate | Criterion |
|---|---|
| Residual | native sequence matched in order; unmatched=0; attribution to dedup |
| Inventory | all accessible datasets listed; UNKNOWN not filled |
| Impact | affected/superseded/revalidated classes with evidence |
| Contract | schema + round-trip + invalid rejection + golden fixture |
| Calibration | synthetic recovery within declared noise; gauge failures flagged |
| Observation | full 6D rank 9; position-only rank <9; protocol sizes compared |
| Gazebo | runtime PASS or reproducible blocker with interface evidence |

## 5. Threats to validity

- No recorder manifest for `1127-20`.
- No independent physical pose or TCP/gripper measurement.
- Synthetic recovery is not physical calibration.
- The native `truth_source=bus_read` is not independent.
- Dataset inventory includes datasets not processed frame-by-frame.
- No post-merge regression.

## 6. Outputs

`result.md`, `KIC-G1.1-REPORT.md`, `KIC-HISTORICAL-IMPACT-REPORT.md`,
`KIC-IDENTIFIABILITY-REPORT.md`, `KIC-G2-READINESS-REPORT.md`,
`KIC-G2-INDEPENDENT-OBSERVATION-PROTOCOL.md`, benchmark suites and machine-
readable evidence.
