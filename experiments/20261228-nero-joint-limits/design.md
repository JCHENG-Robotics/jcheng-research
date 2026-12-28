# Method: NERO joint limits and speeds

## Setup

Two AgileX NERO 7-DoF arms, both firmware 1.21, 1 Mbps CAN, vendor `pyAgxArm` SDK, no payload. Reference: NERO user manual V1.0.0, section 1.2. Controller limits were read back over CAN on both arms on 28 December 2026 and are listed in [controller-limits.csv](data/controller-limits.csv). No controller parameter was written.

The test sent commands **directly through the vendor SDK**, not through the ecosystem `ExecuteMotion` path. It is a bench measurement and not evidence for any system-layer motion path. The on-site operator confirmed the surroundings and authorized the motion separately for each arm.

## Procedure

- **Angle:** from the zero pose, each joint moved alone at 5% speed to 2° inside its controller limit, in both directions. J2 used a bent elbow to keep the forearm clear of the table.
- **Speed:** each joint made one round trip at 25, 50, 75 and 100% speed (J7 of arm 1 also at 10%), staying 5° inside its limits. J2 covered 0° to 95° only.
- **Stops:** the program held position on interruption, timeout or a 1 s stall, and used the damped electronic stop on a reported fault. None of these occurred.

- **Speed-setting experiment (arm 2, J5):** moves between -75° and 75°, resending the speed command before every move. Conditions: unchanged 50% starting in either direction, a 3 s pause before each move, and alternating 49% and 50%.
- **Gripper (arm 2):** two trial moves, then two full open and close cycles at a 1 N force target, with the arm holding a folded pose.

## Public data: `data/segments.csv` and `data/segments-arm2.csv`

One row per one-way movement, recomputed from the raw logs for this record. The first file is arm 1 and the second is arm 2, calculated the same way. The logs hold one direction per angle movement; returns to the base pose were not logged.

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

In `data/speed-setting-experiment.csv`, `mid_speed_deg_s` is the mean speed from -12° to 12° and `scaled_to_100_deg_s` divides it by the setting. `previous_percent` is the setting of the move before.

## Not published

Raw joint logs, the motion scripts and device identifiers stay private. The scripts command the arm directly, so they are not offered as reusable tools. Their digests are in [sources.sha256](logs/sources.sha256).

Those files are held in the private `piper-nero` repository. Paths and digests in the list refer to revision `d4b668bd0f7f6182b20397b82d37328763a11f1d`, except the entry marked `@fc60698`, which is the earlier arm 1 report at `fc60698ec734e250d4957030898d94c705b2e884`. The owner can check each digest against these revisions.
