# Results: NERO joint limits and speeds

**On both arms, the controller limits differ from the manual on six of seven angle ranges, and J4 is limited to 180°/s instead of 225°/s. Use the controller values for planning, and read them back from your own arm first.**

Evidence grade C: the [limit readback](data/controller-limits.csv) and motion data are dated and included here, but no external instrument was used and no acceptance evidence exists under `jcheng-*/evidence/`.

## Angle limits

All 14 movements on each arm reached their target, 2° inside the controller limit. The source record gives a settled error of at most 0.03°. The last 2° and the mechanical stops were not tested.

| Joint | Manual | Controller | Reached |
|---|---|---|---|
| J1 | -157° to 157° | -155° to 155° | -153° to 153° |
| J2 | -15° to 190° | -100° to 100° | -98° to 98° |
| J3 | -160° to 160° | -158° to 158° | -156° to 156° |
| J4 | -60° to 125° | -58° to 123° | -56° to 121° |
| J5 | -160° to 160° | -158° to 158° | -156° to 156° |
| J6 | -43° to 58° | -42° to 55° | -40° to 53° |
| J7 | -90° to 90° | -90° to 90° | -88° to 88° |

The J2 difference is probably a 90° change of zero: the manual range minus 90° is -105° to 100°. This is an inference. The SDK preset stops J6 at 50°, below the controller's 55°.

## Speed at the 100% setting (°/s)

| Joint | Manual | Controller limit | Measured peak, arm 1 / arm 2 | Highest possible for the travel | Reading |
|---|---:|---:|---:|---:|---|
| J1 | 180 | 180 | 180 / 180 | 185 | matches the manual |
| J2 | 180 | 180 | 104 / 105 | 104 | travel too short |
| J3 | 180 | 180 | 180 / 181 | 209 | matches the manual |
| J4 | 225 | **180** | 157 / 157 | 157 | travel too short at 100%; see below |
| J5 | 225 | 225 | 209 / 209 | 209 | travel too short |
| J6 | 225 | 225 | 98 / 96 | 112 | travel too short; peak from position |
| J7 | 225 | 225 | 156 / 156 | 156 | travel too short |

"Highest possible" is √(acceleration limit × travel), accelerating for half the travel and braking for the other half. The acceleration limits are 2.0 rad/s² for J1 and J2 and 2.5 rad/s² for the rest.

For J4, the 75% setting peaked at 136°/s on arm 1 and 138°/s on arm 2. That matches 75% of 180°/s (135), not 75% of 225°/s (169).

## Moves slow down when the speed percentage does not change

On arm 1, the return leg at each setting was slower than the first leg. Arm 2 behaved the same way, and a controlled experiment on its J5 (limit 225°/s) isolated the trigger. Speeds are scaled to the 100% setting:

| Condition | Successive legs (°/s) |
|---|---|
| Always 50%, first leg positive | 223, 168, 174, 171 |
| Always 50%, first leg negative | 224, 169, 169, 171 |
| Still 50%, 3 s pause before each leg | 166, 170 |
| Alternating 49% and 50% | 225, 219, 220, 226 |

The first leg of the first two rows followed a change from 5% to 50%. Direction and pauses made no difference. A changed percentage gave the joint's own limit; an unchanged one gave about 171°/s × the setting. Planning code should therefore not assume that one percentage always means one speed. Alternating nearby percentages avoided the drop here, but it is not a documented method and was tested only on J5. The cause inside the firmware is unknown.

## Gripper on arm 2

All six moves arrived without a reported fault.

| Target (mm) | Reached (mm) | Time (s) |
|---:|---:|---:|
| 85 | 84.57 | 0.5 |
| 50 | 50.45 | 0.3 |
| 0 (twice) | 0.78 | 1.9 |
| 98 (twice) | 97.63 | 0.4 |

Grip force was not measured. After the test had disabled the gripper, one further command to close to 3 mm produced no movement and no fault; the cause was not investigated.

## Unexplained observations

1. **J6 speed feedback** reads about 1.25 times the speed derived from position. The two agree on the other joints at steady speed. Both arms show this.
2. **J4 limit.** Whether the manual is wrong or the factory setting differs is a question for the vendor.

## Sag after disabling

Both arms were disabled from the same folded pose while a person supported them.

| Joint | Before | Arm 1 settled | Arm 2 settled |
|---|---:|---:|---:|
| J2 | -98.0° | -100.8° | -100.5° |
| J4 | 121.0° | 125.9° | 125.9° |
| J7 | 88.0° | 97.2° | 97.0° |

Arm 1 took about 4 s, and its J7 swung through 41° on the way. Arm 2 was nearly still after 2 s. All three joints end outside the controller limits. Support the arm and wrist before disabling, and expect to need a recovery move afterwards.

## Limitations

- Two arms, one session each, one round trip per setting, no payload. No repeatability or accuracy claim.
- Speeds come from joint feedback; no external instrument was used.
- At 75 and 100%, several joints were still accelerating at mid-travel, so their mid-travel speed is not a steady speed.
- Stopping distance, stop latency, Cartesian accuracy and grip force were not tested.
