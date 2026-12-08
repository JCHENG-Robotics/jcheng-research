# GSH grasp stability — study design

**Experiment ID:** `20261208-gsh-grasp-stability`
**Task:** GSH-20261208-G1 · Generation 1
**Research theme:** grasp stability and object pose preservation in contact-rich
manipulation under physical uncertainty.

```
OFFLINE ONLY / NO REAL ROBOT MOTION
Level L2 (rigid-body contact physics, one engine, MuJoCo)
SIMULATION RESULTS ONLY
```

> This design is **retrospective** for the exploratory workstreams (A–G): the
> thresholds and the selection rule post-date some of those runs. The
> **confirmatory** block (Workstream H) is preregistered: its protocol is
> written and SHA-256 hashed before any confirmatory run, and the hash is in
> `evidence/20261208_gsh/H_ablation/H1_protocol.json`. No exploratory run is
> ever relabelled as preregistered.

---

## 1. Research question

In contact-rich manipulation, how do **gripper geometry**, **contact dynamics**,
**grasp offset** and **motion trajectory** each contribute to the pose stability
of the manipulated object?

The system under study is a PiPER X arm with a parallel-jaw gripper carrying a
measured 128 × 86 × 44 mm, 69 g tray 154 mm across a table in the MuJoCo twin.
The DTC-CRM predecessor measured a 7.12 mm arrival error against a 0.4 mm
allowance and attributed it to a grasp that "slides inside the pinch". This
study tests that attribution before trying to fix it.

## 2. Hypotheses

| id | hypothesis | outcome in this study |
|---|---|---|
| H1 | the measured pad face improves model-internal grasp stability over the original collision primitives | **weakly supported**: 4.97 → 4.28 mm (step), 0.028 → 0.017 mm (smooth); far smaller than the trajectory effect |
| H2 | initial grasp offset measurably affects static and dynamic slip | **supported, asymmetric**: offsets along the closing axis are catastrophic and non-monotonic (1 mm and 3 mm lose the grasp; 2 mm does not); offsets perpendicular to it are smooth and monotone |
| H3 | transport acceleration and jerk measurably affect relative pose stability | **supported**: the smooth profile removes 2.48 of 2.63 mm of lift-phase drift and 2.90 of 3.16 mm of transport drift |
| H4 | a self-centering geometry reduces initial grasp offset | **supported in simulation**: a 20° V insert raises grasp success from 1/5 to 5/5 across a 0–3 mm closing-axis offset grid |
| H5 | geometry and control improvements interact | **supported**: the V insert helps most when the motion is impulsive and is neutral-to-harmful for accuracy when the motion is already smooth |
| H6 | lower end-effector error is not equivalent to lower object error | **supported**: the EE tracks its horizontal waypoint to 0.02–0.28 mm while the object arrives 0.03–23 mm off, depending on grasp and profile |

## 3. System under test

* Model: `pipelines/piper_x_mujoco/rjx/mujoco/models/piper_x_gripper.xml`
  (checked in; not re-authored). Meshes from the pinned v1.1 URDF overlay.
* Tray: injected free body, measured 128 × 86 × 44 mm outer, 5.6 mm walls,
  69 g, inertia from the DTC-CRM parameter registry.
* Engine: MuJoCo 3.3.7, `timestep=0.001`, `integrator=implicitfast`,
  `cone=elliptic`, `impratio=10`, joint `frictionloss=0.3` N·m, `armature=0.005`.
* Gripper: position servo, `kp=200 N/m`, `kv=5`, `ctrlrange 0..0.1`,
  `forcerange ±20 N`; finger coupling by equality `±0.5·gripper`.
* Everything is frozen by `SceneConfig.fingerprint()` / `EpisodeSpec.fingerprint()`
  and recorded in every run.

### Known model limitations (declared, not corrected)

1. Pad thickness 3.0 mm is **ASSUMED** from the v1.1 pad STL; it was never
   measured. Mounting offset is inherited from the original model (UNKNOWN).
2. The gripper position gain (200 N/m) is implausibly soft for a real gripper;
   the clamp force is only obtained by saturating the ±20 N forcerange. Closure
   is a command, not a calibrated force.
3. Friction 0.30 is a literature value. MuJoCo's `priority="1"` on the pad geom
   makes the pad coefficient authoritative (measured, see E4), so the tray value
   alone cannot be swept.
4. The arm has ~4 mm vertical steady-state error under load at this joint
   friction. Only horizontal metrics are thresholded.
5. Rigid bodies, engine-default contact stiffness. Real pad compliance is not
   modelled.
6. Verification uses simulator pose. Every use of ground-truth state is labelled
   `ORACLE_*` (the T4 drift signal, the B7 centering reference).

## 4. Independent variables

| factor | levels | why |
|---|---|---|
| grasp offset along base x | −2, −1.5, −1, −0.5, 0, 0.5, 0.75, 1, 1.75, 2 mm | DTC-CRM observed sub-mm to multi-mm offsets; this is the direction the tray was seen to drift |
| grasp offset along base y (closing axis) | 0, 0.25, 0.4, 0.5 mm dev; 0.25, 0.4 mm held-out | one finger can miss the wall here; larger values are a separate failure study |
| Coulomb friction (pad geom) | 0.20, 0.30, 0.40 dev; 0.25, 0.35 held-out | the inherited DTC-CRM bracket |
| pad collision geometry | G0 original boxes, G1 measured face, G2 rounded (capsule) | isolates the measured-geometry hypothesis |
| motion profile | step (DTC-CRM), minjerk lift only, minjerk transport only, minjerk both | isolates acceleration/jerk |
| clamp force ceiling | ±20 N (model), ±40 N | the only way clamp force varies, because the servo is saturated |
| self-centering insert | none, V 20°, V 30°, compliant `solref` | virtual mechanism study |

## 5. Dependent variables (pre-declared)

**Primary:** `transport_final_translation_error_mm` — horizontal distance between
the tray origin and the slot centre after the transport has settled.

**Secondary:** object-to-gripper relative drift (T_E_O change), grasp success,
rotation drift, static hold slip, contact force balance, task completion time,
object drop, recovery count, solver warnings.

Graded levels, declared before the confirmatory campaign:

| level | threshold |
|---|---|
| A | ≤ 5.0 mm |
| B | ≤ 2.0 mm |
| C | ≤ 1.0 mm |
| D | ≤ 0.4 mm |

0.4 mm is what the measured 0.5 mm/side slot clearance buys before jamming. It
is **not** a verified real insertion requirement.

## 6. Controlled variables

Same tray mass, inertia and pose distribution; same pick point (x = 0.34 m);
same 154 mm transport endpoints; same clamp command per group; same settle
criterion; same logger decimation; same engine build. Two runs differ only by
the fields that differ in `EpisodeSpec`.

## 7. Experimental unit and replication

The simulation is **deterministic** for a fixed scene: repeated runs of one
scenario are bit-identical and are *not* independent samples. The independent
unit is therefore the **scenario** (a distinct combination of offset, friction
and profile). This is stated in the protocol and no seed variation is claimed as
replication.

## 8. Confirmatory block (Workstream H)

* Groups B0–B7 as declared in the protocol, each run over the full development
  scenario set.
* Selection rule, applied once to the development set only:
  *among groups with grasp success ≥ 0.90, choose the lowest median transport
  error; break ties by the lower mean peak end-effector speed.*
* Held-out scenarios use offset and friction values that appear in no
  development scenario. The held-out set is run once, after selection.
* Statistics: paired differences per scenario; n, mean, median, sd, IQR,
  bootstrap 95 % CI of the median, Cliff's delta against B0. Failures are
  reported as a separate rate and never silently dropped from the error
  statistics.

### 8.1 Amendment — block 1 outcome and block 2 protocol

Block 1 ran as registered (protocol sha256 `8f972d87ee35e8…c95aa9e`, 240
development scenarios, B0–B7). Its selection rule returned **B7_oracle**, which
uses simulator ground truth for the pre-grasp pose and is not deployable: no
registered group paired G0 with the minimum-jerk profile, so no deployable
candidate could satisfy the rule. The outcome is retained in `result.md`; no
block-1 scenario was reused.

Block 2 is a **registered replacement** for the selection stage, not a rerun of
block 1. Protocol `gsh-g1-confirmatory-2` (sha256
`74c4289c15d88259bdc22ba698eb6971ba0ed0152f665d6b6e9d3df3d4ed9e16`) was written
before the block-2 runs and registers B0, B8 (G0 + minimum-jerk), B9 (V20 +
minimum-jerk) and B10 (G0 + minimum-jerk + oracle, a bound) on a disjoint
scenario grid (x ∈ {±0.6, ±1.6} mm, y ∈ {0.30, 0.45} mm, μ ∈ {0.22, 0.38}).
Its selection rule adds an explicit deployability filter (`correction=False`)
and chose B8 from B0/B8/B9 on the block-2 grid. The statistics in `result.md`
are then computed on that same grid, so they are a **selection-set**
comparison, not an untouched held-out evaluation; a second untouched grid would
be needed for the latter. Deviations from this section as originally written:
new scenario grid, B8–B10 naming, deployability filter, and no independent
evaluation set.

## 9. What would falsify the main conclusion

If, with the motion profile held smooth, the object-to-gripper drift did **not**
fall below the level-A threshold; or if the drift reduction came from reduced
path length rather than reduced acceleration; or if the effect vanished at the
low friction end of the bracket. The friction sweep and the paired design exist
to test the last of these.

## 10. Threats to validity

* **Model artefact.** The slip may be a property of the regularised contact
  solver rather than of any physical gripper. The finding is therefore stated as
  model-internal; no hardware claim is made.
* **Actuator unrealism.** kp = 200 N/m and force saturation mean the model
  cannot represent a real gripper's force loop. Clamp-force conclusions are
  limited to "in this model".
* **Geometry provenance.** Pad thickness and mounting offset are assumed. G1 is
  "measured face, assumed body", never "calibrated pad".
* **Post-hoc thresholds.** Levels A–D are inherited from the slot clearance, not
  fitted to results, but the exploratory workstreams were not preregistered.
* **Single engine.** No engine is declared authoritative while X-002 stands.

## 11. Reproduction

```bash
python scripts/gsh_baseline.py   --out evidence/20261208_gsh   # A, C2/C3
python scripts/gsh_gripper.py    --out evidence/20261208_gsh   # C1..C5
python scripts/gsh_static.py     --out evidence/20261208_gsh   # E
python scripts/gsh_transport.py  --out evidence/20261208_gsh   # F
python scripts/gsh_geometry.py   --out evidence/20261208_gsh   # B, D
python scripts/gsh_selfcentering.py --out evidence/20261208_gsh # G
python scripts/gsh_ablation.py   --out evidence/20261208_gsh   # H
```

All are offline: no device, no CAN, no serial, no DDS, no network.
