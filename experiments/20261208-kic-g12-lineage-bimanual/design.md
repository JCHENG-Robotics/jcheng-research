# KIC G1.2 — image lineage, bimanual identity and solver robustness

- **Task:** `TASK-KIC-20261208-G12-G2R1`
- **Date:** 2026-12-08
- **Status:** executed offline; no real robot/device/motion
- **Predecessors:** KIC G1, G1.1
- **Engineering report and reproduction:** [version-pinned evidence](evidence.md)

## Questions

- **RQ1** Can the 586-frame image dedup be reproduced from the actual videos,
  not just from state sequence alignment?
- **RQ2** What temporal information was lost, and does it affect static
  kinematic identity vs training timing?
- **RQ3** Are the 14-D bimanual datasets two independently identifiable arms
  with a verified relative frame?
- **RQ4** Does the calibration solver's mixed-unit headline error survive a
  per-unit, covariance, multi-start, robust-loss and held-out audit?
- **RQ5** Is any independent historical 6D observation admissible for K2?
- **RQ6** Can Gazebo runtime be verified or the blocker reproduced?
- **RQ7** Can the KIC interface be used outside Studio/PiPER X without
  rewriting the ecosystem?

## Methods

1. Decode the actual top/left-wrist videos; hash decoded pixels; reproduce the
   importer's consecutive-frame duplicate rule; compare kept counts/states and
   sampled PNG hashes to the native dataset.
2. Classify dropped states as duplicate/unique; measure state jumps, gripper
   motion, temporal compression.
3. Map each 7-D bimanual block through the inferred normalized arm mapping;
   run per-arm FK; swap/perturbation/synchronization ablations; do not invent
   an inter-arm extrinsic.
4. Re-run solver validation with per-unit errors, 10 trials, covariance
   coverage, multi-start, Huber/soft_l1/linear, held-out and gauge cases.
5. Inventory existing camera/cell/TCP/tray-pose evidence against K2 admission
   rules.
6. Probe isolated Gazebo services/topics; retain BLOCKED if no joint setter.
7. Build a read-only diagnostic CLI/API and test a synthetic mixed-DOF adapter
   plus the real Gate-2 model when `xacro` is available.

## Acceptance criteria

| Gate | Criterion |
|---|---|
| Image dedup | 25,541 kept, 586 dropped, 94 unique drops, all 51 episode counts and state sequences match, and all 51 top-camera PNG samples match |
| Temporal | compression and gripper-motion drops quantified |
| Bimanual | per-arm FK, swap/perturbation, explicit extrinsic UNKNOWN |
| Solver | per-unit errors, coverage, multi-start, robust loss, held-out |
| K2 | admissibility audit; no circular FK |
| Gazebo | PASS or reproducible blocker |
| Studio | stable CLI/API; no production motion change |
| Portability | mixed-DOF contract/FK test |

## Threats

- No recorder manifest for 1127-20.
- No independent physical pose/TCP/gripper measurement.
- Synthetic solver evidence is not physical.
- Bimanual identity lacks independent left/right/extrinsic evidence.
- No post-merge regression for unmerged KIC PRs.
