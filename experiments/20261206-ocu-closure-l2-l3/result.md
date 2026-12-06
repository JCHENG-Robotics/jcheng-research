# OCU Closure L2/L3 — result

> Exploratory engineering verification (see `design.md`). Not a pre-registered
> confirmatory study and not a hardware result.

## Q1 — L2 physics execution

| Field | Value |
|---|---|
| Gazebo | 8.15.0 |
| Physics engine | dartsim |
| World | `piper_x_lab.sdf`, `sha256:c579b51a…` |
| Entity creation | success |
| Controllers | joint_state_broadcaster, arm_controller, gripper_controller activated |
| Goal | `FollowJointTrajectory` `SUCCEEDED` |
| Commanded (rad) | `[0.2, 0.3, -0.5, 0, 0, 0]` |
| Measured before (rad) | `[-0.0409, ~0, -0.0068, 0.0443, 0.0224, 0.0299]` |
| Measured after (rad) | `[0.2405, 0.2840, -0.5146, 0.0113, 0.0160, 0.0241]` |
| Max measured-minus-commanded | 0.0405 rad (joint1) |
| Outcome | `PASS_L2_SUBTASK` |

The joints moved under physics to the commanded region, with a visible
steady-state deviation (notably joints 4–6). **Yes for Q1**, for one bounded
joint sub-task.

### Contact limitation (important)

Dartsim reports that mesh collision construction is not implemented, and the
Piper X model uses mesh collisions. The arm therefore has **no collision
geometry** in this build. Contact, grasp and insertion are **not simulated**.
Any tray/pick task claim would be unsupported.

## Q2 — fail-closed control

A missing world path made the launcher exit non-zero with no sub-task. Outcome
`PASS_FAIL_CLOSED`. One negative control, not a survey of startup faults.

## Q3 — L3 replay

| Field | Value |
|---|---|
| Dataset | `own-real-piper_x-20261129-000004` (`source_class: own-real`) |
| Episode | `ep_0000` |
| Frames | 511 / 511 valid |
| Nominal fps | 30 |
| Timestamps | strictly increasing |
| State vs bus measurement | max abs diff 0.0 |
| Digest | stable across two replays (`sha256:52d33095…`) |
| Mode | `OBSERVATION` |
| Motion authority | `none` |

**Yes for Q3**, for one episode.

## Q4 — no motion authority

The replay module exposes no publisher, lease or hardware path; the evidence
marks `motion_authority: none` and `hardware_access: false`. Confirmed at the
code and evidence level.

## Negative / unchanged results

- **OCU-B01 retrieval** remains a negative result: historical cross-episode
  retrieval did not beat zero-order hold under the reported conditions. Nothing
  in this closure reinterprets or hides it.
- L2 task-level success is **not** established.
- Sim-to-real accuracy is **not** measured.

## Threats to validity

- Single plant, single nominal run, single negative control.
- Mesh collisions absent; contact physics cannot be studied with this model.
- The startup path had a timing race; successful runs required a clean state.
- One real dataset, one session/device/scene, one episode, outcome `unknown`.
- Benchmark results are `inconclusive` by protocol (no performance threshold).
- All evidence is offline; nothing here transfers to real-robot safety.
