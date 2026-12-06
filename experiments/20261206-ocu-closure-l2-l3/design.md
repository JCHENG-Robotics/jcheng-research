# OCU Closure L2/L3 — engineering verification protocol

> **Classification: EXPLORATORY / engineering verification.**
> This protocol was recorded in the same work session as the runs, not
> pre-registered before them. It must never be cited as a pre-registered
> confirmatory experiment. The success criteria below were fixed before the
> *reported* runs but after earlier ad-hoc attempts in the same session; treat
> the results as engineering evidence, not as a statistically planned study.

## Questions

- **Q1 (L2):** does the existing Gazebo plant actually execute physics for a
  bounded joint trajectory, with measured joint motion?
- **Q2 (L2):** does an invalid world fail closed rather than falling back?
- **Q3 (L3):** can one real recorded episode be read, integrity-checked and
  replayed deterministically, with the recorded state matching the bus
  measurements?
- **Q4 (negative control):** does the L3 replay path expose any motion authority?

## Independent variables

- L2: scenario ∈ {nominal, missing-world}; commanded joint target.
- L3: episode ∈ {ep_0000} of dataset `own-real-piper_x-20261129-000004`.

## Dependent variables

- L2: controller readiness, entity creation, physics-engine identity, world
  load, measured joint positions before/after, goal status, mesh-collision
  support, fail-closed outcome.
- L3: frame count, valid frames, timestamp monotonicity, state-vs-measurement
  max abs diff, replay digest stability, motion-authority label.

## Controls

- ROS domain 43 only; `GZ_PARTITION` unique per run; no device/CAN/serial.
- Manual clock not used for L2 (real sim clock); nothing is teleported.
- The same world file hash is recorded in evidence.

## Success criteria (fixed before the reported runs)

- L2 nominal: controllers active, entity created, dartsim loaded, world loaded,
  goal `SUCCEEDED`, measured joints moved by >0.05 rad.
- L2 missing-world: launcher exits non-zero without starting a sub-task.
- L3: 511/511 valid frames, strictly increasing timestamps, state-vs-measurement
  max abs diff ≤ 1e-9, identical digest on a second replay.

## Explicit non-goals

- Contact, grasp, insertion or task success (collision meshes are unsupported).
- Sim-to-real accuracy or calibration.
- Any hardware safety claim.
- Generalisation beyond one dataset/episode and one plant.

## Data handling

The real dataset stays local. Only fingerprints, aggregate metrics and
sanitised metadata are recorded here. No raw laboratory images are uploaded.
