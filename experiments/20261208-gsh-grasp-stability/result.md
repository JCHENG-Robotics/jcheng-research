# GSH grasp stability — result

**Experiment ID:** `20261208-gsh-grasp-stability`
**Design:** [`design.md`](design.md)
**Task:** GSH-20261208-G1
**Engine:** MuJoCo 3.3.7 · L2 (rigid-body contact, one engine)

```
OFFLINE ONLY / SIMULATION RESULTS ONLY
REAL-ROBOT SAFETY VERIFIED = NO
DEPLOYMENT READY          = NO
```

---

## Headline

The inherited explanation for the 7.12 mm C4 transport error — "the tray slides
inside the pinch, so it is decoupled from arm motion" — is **not supported as a
continuous-slip mechanism**. The object-to-gripper transform is *not* perfectly
rigid: 2.63 mm (lift) and 3.16 mm (transport) of relative motion appear during
the first few hundred milliseconds of a step move. That motion is transient and
settles; what persists is a slow static creep of ≈56 µm/s (0.55 mm over 10 s,
both lift profiles), not the 7.2 mm transport residual. The residual instead
tracks the arm's own step response, and is removed by smoothing the motion.

Trajectory shaping alone reduced the **selection-set** median transport error
from **7.364 mm to 1.076 mm** (paired median −5.82 mm, 95 % CI [−10.57, −2.31],
Cliff's δ = −0.75) with no change to geometry, friction, clamp or controller.
This is not an independent confirmation: the same 16 scenarios were used to
choose B8 and to report its statistics (see the block-2 note below).

With the impulsive part removed, what remains is not continuous slip: the
transport residual correlates with the pre-grasp offset at **r = 0.9984**. The
C4 accuracy problem becomes a *centering* problem.

On the block-2 offset grid, Level D (0.4 mm) was **not** reached by any
deployable configuration; only oracle pre-grasp centering (0.028 mm) reached
it, as a diagnostic upper bound. This is a robustness statement for that grid,
not a claim that no deployable configuration reaches 0.4 mm at nominal
centering: the exploratory profile and geometry tables below report 0.017–0.028
mm under smooth motion on their own nominal grids.

Evidence grades follow the research `AGENTS.md` §9 definitions: **S** a
reproducible measurement in the current target system; **A** highly relevant
primary research, public experiment or source-code evidence; **B** credible but
indirect research or engineering evidence; **C** a reasonable inference from the
available evidence that still needs validation; **D** an unverified assumption
or exploratory idea. Model-internal MuJoCo measurements are graded **A** here
(they are observations in a surrogate system, not measurements on the target
robot); causal readings of them are graded **C**.

## Results

### Static stability is not the dominant problem, but creep is real

Hold duration 0.5 → 10 s, μ = 0.30, `E_static.json` `hold_durations` (step lift)
and `hold_durations_smooth_lift` (minimum-jerk lift):

| hold | drift, step lift | drift, smooth lift | rotation, step | grasp kept |
|---|---|---|---|---|
| 0.5 s | 0.027 mm | 0.027 mm | 0.000° | 16/16 |
| 2 s | 0.112 mm | 0.110 mm | 0.026° | 16/16 |
| 5 s | 0.281 mm | 0.275 mm | 0.065° | 16/16 |
| 10 s | 0.564 mm | 0.550 mm | 0.129° | 16/16 |

This is **not** a no-creep result. Both profiles show an approximately constant
≈56 µm/s relative drift while the grip stays closed, so a 10 s hold accumulates
0.55–0.56 mm and exceeds the 0.4 mm Level D allowance. The creep rate is
friction-flat, while the transport error is strongly friction-sensitive
(23.2 mm at μ = 0.15 → 2.1 mm at μ = 0.60). The two effects are therefore
separate: sustained static creep is real but slow and not the lever for the
7.2 mm transport residual.

### Dynamic slip is impulsive

Per-phase `T_E_O` change, μ = 0.30:

| phase | EE travel | object drift | rotation |
|---|---|---|---|
| lift (step command) | 116.5 mm | 2.63 mm | 0.38° |
| hold 0.5 s | ~0 | 0.03 mm | 0.01° |
| transport (step command) | 151.2 mm | 3.16 mm | 1.24° |
| transport settle | ~0 | 0.01 mm | 0.00° |

All of it is acquired at motion onset. The lift also overshoots by 19 mm on a
116 mm move, which is the signature of the underdamped position servo
(kp = 80 N/m, kv = 5 per joint on the arm).

### Profile comparison, 154 mm carry, μ = 0.30

| variant | transport error | levels passed | lift drift | transport drift |
|---|---|---|---|---|
| T0 servo step (baseline) | 4.966 mm | A | 2.63 mm | 3.16 mm |
| T2 slower Cartesian (2.0 s) | 2.744 mm | A | 2.63 mm | 0.04 mm |
| T3 minimum-jerk transport (1.05 s) | 2.756 mm | A | 2.63 mm | 0.26 mm |
| **T3 + minimum-jerk lift** | **0.028 mm** | A–D | 0.16 mm | 0.26 mm |
| T4 reactive slow-down on oracle drift | 2.740 mm | A | 2.63 mm | 0.13 mm |

T2 and T3 show that smoothing the *transport* alone cannot recover the lift's
2.63 mm. T4 shows that reacting to drift, even with perfect information, does not
beat preventing it.

### Geometry is a minor factor

| pad variant | step motion | minimum-jerk motion |
|---|---|---|
| G0 original (2 × 27 × 20 × 3 mm boxes/finger) | 4.966 mm | 0.028 mm |
| G1 measured face (55.25 × 20.85 mm) | 4.279 mm | 0.017 mm |
| G2 rounded (cylindrical) | 4.863 mm | 0.121 mm |

0.69 mm of a 7.2 mm problem. The measured face is real but not the lever.

### Centering is asymmetric and non-monotone

Grasp outcome vs pre-grasp offset, original pads, step motion:

| offset axis | 0 | 0.5 | 1.0 | 2.0 | 3.0 | 5.0 mm |
|---|---|---|---|---|---|---|
| x (perpendicular to closing axis) | ok | ok | ok | ok | ok | ok |
| y (closing axis) | ok | **ok** | **LOST** | ok | **LOST** | — |

At 1 mm and 3 mm **one finger misses the wall** and the other shoves the tray
38–45 mm. At 2 mm it re-grips against the wall's inner face. The failure map is
a contact-topology effect, not a smooth sensitivity.

### Self-centering works, and costs accuracy

| candidate | grasp success over 0–3 mm y-offset | mean error | max closure push |
|---|---|---|---|
| flat G1 | 1/5 | 4.28 mm | 42.1 mm |
| V 20° | **5/5** | 3.68 mm | 6.2 mm |
| V 30° | 3/5 | 5.30 mm | 42.0 mm |
| softened contact | **0/5** | — | 8.8 mm |

With smooth motion the ranking inverts for accuracy: flat 0.017 mm vs V20
3.30 mm at 1 mm offset. Geometry buys grasp robustness and spends pose accuracy.

### Confirmatory block 1 (registered; selection returned a non-deployable group)

Protocol `gsh-g1-confirmatory-1`, full sha256
`8f972d87ee35e810036ce02ff9233eb7ffff936184c7211df35693447c95aa9e`,
registered before the runs: 240 development scenarios (x ∈ {−2, −1, 0, 1,
2} mm, y ∈ {0, 0.5} mm, μ ∈ {0.20, 0.30, 0.40}) over groups B0–B7 and the
selection rule *"among groups with grasp success ≥ 0.90, lowest median
transport error; ties by lower mean peak speed"*, applied once to the
development set.

That rule selected **B7_oracle** (1.00 grasp rate, 0.016 mm median), which uses
simulator ground truth for the pre-grasp pose and is **not deployable**. The
other development diagnostics show why: B1_geometry and B6_combined both had a
0.50 grasp rate, and the best deployable group (B4_transport_only) sat at
2.757 mm. The registered protocol had never included the deployable
G0 + minimum-jerk combination, so no deployable candidate could win. The block-1
block-1 evaluation run (32 scenarios, `H_ablation.json`) therefore compares B0 (median
6.020 mm) with B7 (0.017 mm) only; it is retained here as a diagnostic, not as
the confirmatory result.

This is a design omission, not a data failure. Block 1's outcome and its
non-deployable selection are kept as required by `AGENTS.md`; no scenario from
block 1 was reused.

### Confirmatory block 2 (pre-registered replacement, disjoint scenarios)

Protocol `gsh-g1-confirmatory-2`, full sha256
`74c4289c15d88259bdc22ba698eb6971ba0ed0152f665d6b6e9d3df3d4ed9e16`, written
before the block-2 runs on a disjoint scenario set. It registers the deployable
candidates B0, B8 (G0 + minimum-jerk), B9 (V20 + minimum-jerk) and the
non-deployable bound B10 (G0 + minimum-jerk + oracle centering) on 16 disjoint
scenarios: x ∈ {±0.6, ±1.6} mm, y ∈ {0.30, 0.45} mm, μ ∈ {0.22, 0.38}. The
selection rule excludes `correction=True` groups; **B8 was chosen from
B0/B8/B9** on median transport error over the block-2 grid, and the statistics
below are computed on that **same** grid. The scenarios are disjoint from
block 1, but they are not independent of the block-2 selection: choosing the
winner before reporting does not remove selection bias. The B8 comparison is
therefore a **selection-set comparison**, not an untouched held-out
confirmation; a separate development grid plus an untouched evaluation grid is
required before the word "held-out" can be used. Deviations from the original
design: new scenario grid, new group naming (B8–B10), a deployability filter in
the selection rule, and no independent evaluation set.

| group | deployable | median | mean | max | level D |
|---|---|---|---|---|---|
| B0 original | yes | 7.364 mm | 7.176 mm | 12.865 mm | 0/16 |
| **B8 smooth only** | **yes** | **1.076 mm** | 1.077 mm | 1.601 mm | 0/16 |
| B9 V20 + smooth | yes | 2.439 mm | 2.292 mm | 3.826 mm | 0/16 |
| B10 oracle centering | **no** | 0.028 mm | 0.028 mm | 0.028 mm | 16/16 |

Level pass rates for B8: A 16/16, B 16/16, C 8/16, D 0/16.

`corr(|grasp offset|, transport residual) = 0.9984` for B8; median |offset|
1.10 mm vs median residual 1.076 mm. Across μ = 0.22 → 0.38 the residual moves
by less than 0.02 mm.

## Hypothesis outcomes

| id | verdict | grade |
|---|---|---|
| H1 measured pad face improves stability | **weakly supported** (0.69 mm impulsive, 0.011 mm smooth) | A |
| H2 initial offset affects slip | **supported, asymmetric** — closing axis is catastrophic and non-monotone | A |
| H3 acceleration/jerk affect stability | **supported** — 85 % of the error | A |
| H4 self-centering reduces offset | **supported in simulation** (1/5 → 5/5) | A |
| H5 geometry × control interaction | **supported** — substitutable, not additive | A |
| H6 EE error ≠ object error | **supported** — r = −0.571; EE 0.105 mm vs object residual 4.73 mm | A |

The headline reduction (B0 → B8) and the offset/residual correlation
(r = 0.9984) are **observations**, grade **A**: model-internal MuJoCo results on
one engine, with no measurement on the target robot. The causal reading ("the
arm's step response moves the tray inside the pinch") is a **C**-grade
inference from those observations: it is plausible and consistent with the
phase data, but it has not been validated in a physical system. Downstream
readers should not treat the two as equally strong.

## Negative results kept

* Contact-limited closure **drops the tray**: at aperture 85.0–85.5 mm the grasp
  force is 0.5 N; the servo can only clamp by saturating 0.1 m into the object.
* Clamp stiffness is inert: kp 200 → 20 000 leaves the transport error at 4.968 →
  4.974 mm. Clamp-force ceiling 20 → 40 N is exactly inert at every friction.
* Clamp ceiling 5 N at μ = 0.15: no grasp at all.
* Softened contact (`solref 0.02`) loses the grasp in 5/5 cases.
* Reactive drift control does not beat a proactive smooth profile.
* A steeper V angle (30°) is worse than 20°.
* A V insert is less accurate than a flat pad once the motion is already smooth.

## Validity

Model-internal. The slip may be a property of the regularised contact solver
(elliptic cone, `impratio = 10`) rather than of a physical gripper, and the
gripper actuator (kp = 200 N/m, always force-saturated) is not a plausible
hardware model. Thickness 3.0 mm and mounting offset are assumed/unknown. Single
engine; X-002 is blocked on non-equivalent collision geometry, not resolved.

**No hardware claim is made.** The direct test — the same 154 mm carry on the
real cell with a step command and with a jerk-limited profile — has not been run.

**Evidence vintage.** The numbers above come from the pinned simulation revision
`68645d2c…`. Later review fixes to `scripts/gsh_lab.py` (V-wing tilt axis,
contact-force split, quintic/septic profile order, tray yaw, joint-side clamp
limit) post-date that evidence, so the self-centering, contact-force, profile,
yaw and clamp-ceiling results are **pending re-measurement** on the 5090 host.
The static-hold table was re-derived from the committed `E_static.json` and is
current. Grade A stands for the measurements as recorded; the re-run may move
their values, not the simulation-only scope.

## Reproduce

Scripts and artifacts are pinned to `jcheng-simulation` branch
`gsh/g1-grasp-stability-20261208` @
`68645d2cd57811ff4a8922161a85a4224c45e368` (PR #25 head; manifest commit
`docs(gsh): campaign manifest with per-artifact checksums`):

- `evidence/20261208_gsh/MANIFEST.json` — repository heads, engine and model
  parameters, protocol hashes, every artifact sha256 and byte size;
- `evidence/20261208_gsh/{A_baseline,C_gripper,E_static,F_transport,BD_geometry_centering,G_selfcentering,H_ablation,H2_confirmatory_block2}/`;
- `evidence/20261208_gsh/H_ablation/H1_protocol.json` (block-1 protocol);
- `evidence/20261208_gsh/H2_confirmatory_block2/H2_protocol.json` and
  `H2_confirmatory.json` (block-2 protocol and results);
- scripts `scripts/gsh_lab.py`, `gsh_baseline.py`, `gsh_gripper.py`,
  `gsh_static.py`, `gsh_transport.py`, `gsh_geometry.py`,
  `gsh_selfcentering.py`, `gsh_ablation.py`, `gsh_confirm2.py`.

```bash
git -C jcheng-simulation checkout 68645d2cd57811ff4a8922161a85a4224c45e368
python scripts/gsh_baseline.py      --out evidence/20261208_gsh
python scripts/gsh_gripper.py       --out evidence/20261208_gsh
python scripts/gsh_static.py        --out evidence/20261208_gsh
python scripts/gsh_transport.py     --out evidence/20261208_gsh
python scripts/gsh_geometry.py      --out evidence/20261208_gsh
python scripts/gsh_selfcentering.py --out evidence/20261208_gsh
python scripts/gsh_ablation.py      --out evidence/20261208_gsh
python scripts/gsh_confirm2.py      --out evidence/20261208_gsh
```
