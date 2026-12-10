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

Evidence is pinned to `jcheng-simulation` branch
`kic/g1-kinematic-identity-20261208` @
`7b0c24f85b38adfb1e0fcdb68ff7b47966b5a85f` (PR #26 squash), which carries the
G1.1 artifacts used here:

- `evidence/20261208_kic_g11/calibration_synthetic.json` (sha256
  `755881d798170a5a903ca50be5867d4c47388f0c25e9d8192eef1438f48222fc`)
- `evidence/20261208_kic_g11/gazebo_runtime_blocker.json` (sha256
  `d5956c97c2d8a19b5998c6fa24ec237c62c823cb07e29dd86dd402e53a20c146`)
- `evidence/20261208_kic_g11/observation_protocol.json` (sha256
  `ffcef51067d4f06a40c32deb5d6939ceaf6e7ca0a1c0b381c3767684a62355d8`)
- `evidence/20261208_kic_g11/uncertainty.json` (sha256
  `f3d79c92519edac2df7aff9ba461247d52d003b45630672667fc4c3aa85c120b`)
- `evidence/20261208_kic_g11/SHA256SUMS` (full manifest)
- reports at `KIC-G1.1-REPORT.md`, `KIC-HISTORICAL-IMPACT-REPORT.md`,
  `KIC-IDENTIFIABILITY-REPORT.md`, `KIC-G2-READINESS-REPORT.md`,
  `KIC-G2-INDEPENDENT-OBSERVATION-PROTOCOL.md`; scripts under `scripts/`
  (`kic_calibration_synthetic.py`, `kic_gazebo_runtime_blocker.py`,
  `kic_observation_protocol.py`, `kic_uncertainty.py`).

This research checkout holds `result.md` and the narrative record; the G1 record
cites `jcheng-simulation` `ccb04fa509f25a92d17a203cb5321e8dcf23eee9`
(`evidence/20261208_kic/`). The machine-readable G1.1 artifacts live only at the
pinned simulation revision above.
