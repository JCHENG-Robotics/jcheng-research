# Method: NERO joint limits and speeds

## Setup

One AgileX NERO 7-DoF arm, firmware 1.21, 1 Mbps CAN, vendor `pyAgxArm` SDK, no payload. Reference: NERO user manual V1.0.0, section 1.2. Controller limits were read back over CAN. No controller parameter was written.

The test sent commands **directly through the vendor SDK**, not through the ecosystem `ExecuteMotion` path. It is a bench measurement and not evidence for any system-layer motion path. The source record does not state who authorized the session, so that must be added before the result is cited as acceptance evidence.

## Procedure

- **Angle:** from the zero pose, each joint moved alone at 5% speed to 2° inside its controller limit, in both directions. J2 used a bent elbow to keep the forearm clear of the table.
- **Speed:** each joint made one round trip at 25, 50, 75 and 100% speed (J7 also at 10%), staying 5° inside its limits. J2 covered 0° to 95° only.
- **Stops:** the program held position on interruption, timeout or a 1 s stall, and used the damped electronic stop on a reported fault. None of these occurred.

## Public data: `data/segments.csv`

One row per one-way movement, recomputed from the raw logs for this record. The logs hold one direction per angle movement; returns to the base pose were not logged.

| Field | Meaning |
|---|---|
| `phase` | `angle` or `speed` |
| `joint`, `percent` | joint number and speed setting |
| `leg`, `direction` | order within that setting and sign of travel; the `angle` rows number each direction separately |
| `samples` | samples with distinct timestamps |
| `start_deg`, `end_deg`, `duration_s` | first and last logged position, and time between them |
| `mid_speed_deg_s` | mean speed between 40% and 60% of travel, from position |
| `peak_feedback_deg_s` | highest speed reported by the motor |
| `peak_diff200ms_deg_s` | highest speed from position over a window of at least 200 ms |

`end_deg` is where logging stopped, within 0.3° of the target, not the settled position.

## Not published

Raw joint logs, the motion scripts and device identifiers stay private. The scripts command the arm directly, so they are not offered as reusable tools. Their digests are in [sources.sha256](logs/sources.sha256).
