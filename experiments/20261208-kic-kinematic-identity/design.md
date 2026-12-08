# KIC Generation-1 — kinematic identity and cross-engine consistency

- **Date:** 2026-12-08
- **Status:** executed offline; no real robot, device, CAN, serial or hardware access
- **Task:** KIC-20261208-G1
- **Engineering protocol:** `jcheng-simulation/docs/KIC-ACCEPTANCE-PROTOCOL.md`
  (frozen before the confirmatory cross-engine runs)
- **Data:** `1127-20` and the reference raw capture
  `piper_20261129_085556_train`; canonical `own-real-piper_x-20261129-000004`
  is used only as a known conversion check

## 1. Questions

- **RQ1** How much does a units/semantic error change the reconstructed tool
  trajectory?
- **RQ2** Are joint signs, zero offsets and the TCP identifiable from the
  available data?
- **RQ3** Do the URDF reference FK, MuJoCo and Gazebo's SDFormat conversion
  agree at the same joint states?
- **RQ4** Which gripper quantity is being recorded, and can it be compared to
  the model opening?
- **RQ5** After semantic correction, what remains unverified in the
  historical trajectory?

## 2. Data roles

| Role | Dataset | Evidence |
|---|---|---|
| Recorder reference | `piper_20261129_085556_train` | raw LeRobot v3, 51 episodes / 26,127 frames; manifest names the source dataset |
| Canonical check | `own-real-piper_x-20261129-000004` | native `jcheng.dataset.v1`, measured/bus-read claim, 51 episodes / 25,541 frames |
| Target historical | `1127-20` | raw LeRobot v3, 20 episodes / 9,600 frames; no recorder manifest |

The two raw datasets share the same seven feature names, `robot_type` and
30 fps. That supports a common recorder family but does not prove the target's
provenance. `1127-20` is therefore `INFERRED`, not `VERIFIED`.

## 3. Candidate mappings (fixed before comparison)

1. `piper_m100_100_calibrated_v1`: raw arm `-100..100` through the recorder
   `MotorCalibration` to degrees, then radians; gripper `0..100` to `0.0995 m`.
2. `piper_m100_100_calibrated_inverted_gripper_v1`: same arm mapping, but raw
   gripper low = open, high = closed (the observed `1127-20` sequence).
3. `raw_degrees_hypothesis`: raw arm as degrees, gripper as mm.
4. `raw_radians_hypothesis`: raw arm as radians, gripper as mm.

No continuous parameter is fitted. No candidate is selected by minimizing an
end-effector error.

## 4. Ablation and controls

- **K0** raw radians (explicit negative control).
- **K1** unit correction only (normalized mapping).
- **K2** ordering: not applicable; field names are explicit.
- **K3** sign: all-positive vs documented alternatives, including J4 flip.
- **K4** zero offset: zero vs a model-limit-fitting J4 −5° counterexample.
- **K5** frame: flange, gripper base and 150 mm tool candidate.
- **K6** gripper normal vs inverted.
- **K7** independent validation: unavailable.

Synthetic negative controls are not used as evidence about the historical
recording; they are covered by the unit tests in `jcheng-learning`.

## 5. Metrics and accepted thresholds

- translation error in metres and orientation error in radians;
- frames within the recorder/firmware envelope and within the narrower URDF
  limits;
- frames below the base plane (`base_link` z = 0), reported, not assumed
  physically impossible;
- K1 reference-FK vs MuJoCo `mj_forward`: `1e-4 m` and `1e-4 rad`;
- Gazebo SDFormat conversion: `1e-4 m` and `1e-4 rad`;
- historical reconstruction: all 9,600 frames valid under the firmware
  envelope, zero below-base frames, K1 within threshold.

K2 (independent pose) and K3 (recorded-command dynamics) are only allowed to
pass with independent observations and confirmed command semantics; neither
exists. They remain BLOCKED.

## 6. Threats to validity

- No recorder manifest for `1127-20`.
- No independent historical end-effector/object pose.
- The state column is a measured candidate, not an independently verified
  measurement.
- The URDF and both engines share the same upstream geometry; agreement is not
  physical accuracy.
- The gripper's 103.08 mm caliper value has no recorded measurement definition.
- The narrower URDF J4/J5 limits conflict with the recorder's wider range.
- Physics/contact differences are outside this experiment.

## 7. Planned outputs

`result.md`; claim-evidence matrix; handoff notes for GSH and OCM; a benchmark
suite consumed from the simulation/learning evidence.
