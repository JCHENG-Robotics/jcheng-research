# Results: NERO joint limits and speeds

**The controller limits, not the manual, describe what this arm will do. Six of seven angle ranges differ from the manual, and J4 is limited to 180°/s instead of 225°/s.**

## Angle limits

All 14 movements reached their target, 2° inside the controller limit. The source record gives a settled error of at most 0.03°. The last 2° and the mechanical stops were not tested.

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

| Joint | Manual | Controller limit | Measured peak | Highest possible for the travel | Reading |
|---|---:|---:|---:|---:|---|
| J1 | 180 | 180 | 180 | 185 | matches the manual |
| J2 | 180 | 180 | 104 | 104 | travel too short |
| J3 | 180 | 180 | 180 | 209 | matches the manual |
| J4 | 225 | **180** | 157 | 157 | travel too short at 100%; see below |
| J5 | 225 | 225 | 209 | 209 | travel too short |
| J6 | 225 | 225 | 98 | 112 | travel too short; peak from position |
| J7 | 225 | 225 | 156 | 156 | travel too short |

"Highest possible" is √(acceleration limit × travel), accelerating for half the travel and braking for the other half. The acceleration limits are 2.0 rad/s² for J1 and J2 and 2.5 rad/s² for the rest.

For J4, the 75% setting peaked at 136°/s. That matches 75% of 180°/s (135), not 75% of 225°/s (169).

## Unexplained observations

1. **Slower return legs.** Mid-travel speed on the first leg after a speed change follows the joint's own limit. The return leg, where it reaches steady speed, falls to about 171°/s × the setting on every joint except J6. At 50%, J5 drops from 111.5 to 85.3°/s and J7 from 110.2 to 85.7°/s. Direction alone does not explain it, because J5 ran at 8.6°/s both ways in the 5% angle test. No controlled experiment was run.
2. **J6 speed feedback** reads about 1.25 times the speed derived from position. The two agree on the other joints at steady speed.
3. **J4 limit.** Whether the manual is wrong or the factory setting differs is a question for the vendor.

## Sag after disabling

From a folded pose, with a person supporting the arm, disabling let it settle in about 4 s with J2, J4 and J7 at -100.8°, 125.9° and 97.2°. All three are outside the controller limits. Support the arm before disabling it, and expect to need a recovery move afterwards.

## Limitations

- One arm, one session, one round trip per setting, no payload. No repeatability or accuracy claim.
- Speeds come from joint feedback; no external instrument was used.
- At 75 and 100%, several joints were still accelerating at mid-travel, so their mid-travel speed is not a steady speed.
- Stopping distance, stop latency, Cartesian accuracy and the second arm were not tested.
