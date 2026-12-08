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
inside the pinch, so it is decoupled from arm motion" — is **refuted**. The tray
is rigidly held; it is displaced by the arm's own step response during the first
few hundred milliseconds of each move, and then it stays put.

Trajectory shaping alone reduced the held-out median transport error from
**7.364 mm to 1.076 mm** (paired median −5.82 mm, 95 % CI [−10.57, −2.31],
Cliff's δ = −0.75) with no change to geometry, friction, clamp or controller.

With the grasp rigid, what remains is not slip: the transport residual
correlates with the pre-grasp offset at **r = 0.9984**. The C4 accuracy problem
becomes a *centering* problem.

Level D (0.4 mm) was **not** reached by any deployable configuration. It was
reached only with oracle pre-grasp centering (0.028 mm), which is a diagnostic
upper bound.

## Results

### Static stability is not the problem

Hold duration 0.5 → 10 s, μ = 0.30, minimum-jerk and step lifts both:

| hold | object-to-gripper drift | rotation | grasp kept |
|---|---|---|---|
| 0.5 s | 0.027 mm | 0.000° | 16/16 |
| 2 s | 0.027 mm | 0.026° | 16/16 |
| 5 s | 0.027 mm | 0.065° | 16/16 |
| 10 s | 0.027 mm | 0.129° | 16/16 |

No creep. A 20× longer hold adds no translational slip, so there is nothing for
friction to fix in the static regime: transport error is friction-sensitive
(23.2 mm at μ = 0.15 → 2.1 mm at μ = 0.60) while static drift is friction-flat.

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

### Confirmatory block 2 (pre-registered, disjoint scenarios)

Protocol hash `74c4289c15d88259…`, written before the runs. 16 scenarios,
x ∈ {±0.6, ±1.6} mm, y ∈ {0.30, 0.45} mm, μ ∈ {0.22, 0.38}.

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

| id | verdict |
|---|---|
| H1 measured pad face improves stability | **weakly supported** (0.69 mm impulsive, 0.011 mm smooth) |
| H2 initial offset affects slip | **supported, asymmetric** — closing axis is catastrophic and non-monotone |
| H3 acceleration/jerk affect stability | **supported** — 85 % of the error |
| H4 self-centering reduces offset | **supported in simulation** (1/5 → 5/5) |
| H5 geometry × control interaction | **supported** — substitutable, not additive |
| H6 EE error ≠ object error | **supported** — r = −0.571; EE 0.105 mm vs object residual 4.73 mm |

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

## Reproduce

```bash
python scripts/gsh_baseline.py     --out evidence/20261208_gsh
python scripts/gsh_gripper.py      --out evidence/20261208_gsh
python scripts/gsh_static.py       --out evidence/20261208_gsh
python scripts/gsh_transport.py    --out evidence/20261208_gsh
python scripts/gsh_geometry.py     --out evidence/20261208_gsh
python scripts/gsh_selfcentering.py --out evidence/20261208_gsh
python scripts/gsh_ablation.py     --out evidence/20261208_gsh
python scripts/gsh_confirm2.py     --out evidence/20261208_gsh
```

Scripts live in `jcheng-simulation/scripts/`; artifacts in
`jcheng-simulation/evidence/20261208_gsh/`.
