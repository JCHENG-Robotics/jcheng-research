# KIC Generation-1 — result

- **Date:** 2026-12-08
- **Status:** offline diagnostics executed; K1 reconstruction PASS; K2/K3 BLOCKED
- **Raw data:** read-only; no episode deleted, clipped, resampled or re-timed
- **Safety:** `REAL-ROBOT SAFETY VERIFIED = NO`, `FUNCTIONAL SAFETY CERTIFIED = NO`,
  `DEPLOYMENT READY = NO`

All paths below are repository-relative in the JCHENG workspace. The detailed
JSON evidence is pinned to the feature branches that produced it:

- `jcheng-simulation` branch `kic/g1-kinematic-identity-20261208` @
  `ccb04fa509f25a92d17a203cb5321e8dcf23eee9`: `evidence/20261208_kic/`
  (`ablation.json`, `mujoco_consistency.json`, `gazebo_consistency.json`,
  `gazebo_runtime_zero.json`, `historical_fk.json`, `identifiability.json`,
  `gripper_identity.json`, `reference_fk.json`, `SHA256SUMS`).
- `jcheng-learning` branch `kic/g1-kinematic-identity-20261208` @
  `92755d7f028bb0dd6ac5f518bc6db59b4b920785`: `evidence/20261208_kic/`
  (`1127-20.audit.json`, `piper_20261129_085556_train.audit.json`,
  `reference_frame_match.json`, `1127-20-reconstruction/`, `SHA256SUMS`).

Both commits are on unmerged feature branches; re-running the scripts or
changing the branch head changes these numbers, so cite the commit together
with the path.

## 1. RQ1 — units dominate the reconstruction

The reference raw capture `piper_20261129_085556_train` maps through the recorder
calibration (`RANGE_M100_100` → calibrated degrees → radians; gripper `0..100`
→ `0.0995 m`) and reproduces 26,033 / 26,127 canonical native states at
five-decimal rounding (99.64%); the first frame is exact. This is a deterministic
numeric match, not a fit.

For `1127-20` (20 episodes, 9,600 frames), the same arm mapping gives:

| Candidate | Joint-frame firmware violations | Frames below base | link6 z min / max |
|---|---:|---:|---:|
| K0 raw radians | 9,173 / 11,520 | 685 / 1,920 | −0.522 / 0.753 m |
| K1 normalized arm | **0** | **0** | **0.148 / 0.448 m** |
| K1b raw degrees | 3,287 / 11,520 | 1,352 / 1,920 | −0.233 / 0.172 m |

(The counts are from the fixed 1-in-5 sample, six arm joints, so the maximum is
11,520 joint-frames.) The normalized mapping keeps every full-resolution frame
inside the recorder/firmware envelope:

- 9,600 / 9,600 frames valid;
- 0 frames below the base plane;
- 63 frames exceed the **narrower** URDF J4 limit while remaining inside the
  recorder/firmware envelope; they are reported, not clipped.

The DTC-CRM conclusion that the arm columns are degrees and that no sign
convention makes the trajectory physical is therefore **not supported**. The
observed ±100 clipping is the normalized recorder domain, not a degree value.

## 2. RQ2 — signs, offsets and TCP are not identifiable

The independent FK Jacobian is rank 6 at all 300 sampled historical states
(min singular value median 0.162, max 1.214), so the historical motion does not
suffer a kinematic rank deficiency.

However, under the declared firmware envelope and the base-plane constraint:

- **16 / 64** sign combinations remain plausible. J2 and J3 must be positive;
  J1, J4, J5 and J6 can be flipped without leaving the envelope or going below
  the base plane. The sign set is therefore
  `NOT_IDENTIFIABLE_FROM_AVAILABLE_DATA`.
- **30** single-joint offset configurations were tested (−5°, −1°, 0°, +1°,
  +5° on each of the six arm joints). **26** stay inside the firmware envelope
  and above the base plane; six of those are the zero-offset baseline, so they
  leave **20 non-zero single-joint offset alternatives**. Excluding the
  baselines, the offset model is `NOT_IDENTIFIABLE_FROM_AVAILABLE_DATA`. A
  J4 −5° offset would remove the 63 URDF-limit violations, but it is a
  model-limit-fitting counterexample, **not adopted**.
- Flange, gripper-base and 150 mm tool TCP candidates shift the reported path;
  no independent pose selects one. TCP is `NOT_IDENTIFIABLE_WITHOUT_INDEPENDENT_POSE`.

These are necessary-condition tests, not claims that the source calibration is
wrong. The recorder calibration is the only source-based mapping; the
alternatives are equivalence candidates.

## 3. RQ3 — engine consistency

| Test | Configurations | Samples | max translation | max orientation | Verdict |
|---|---:|---:|---:|---:|---|
| Reference FK vs MuJoCo 3.3.7 `mj_forward` | 334 | 2,672 links | 4.74e−7 m | 8.89e−7 rad | PASS |
| Reference FK vs Gazebo/SDFormat conversion | 334 | 2,672 links | 1.82e−10 m | 4.71e−8 rad | PASS |
| Real Gazebo runtime, zero state only | 1 | 8 links | 1.75e−10 m | 2.98e−8 rad | PASS (zero only) |

The MuJoCo random sample is restricted to the intersection of the declared
limits because the MJCF limits differ from the URDF:

| Joint | URDF | MJCF |
|---|---|---|
| J1 | ±2.618 | ±2.688 |
| J2 | 0…3.142 | 0…3.403 |
| J3 | −2.967…0 | −3.054…0 |
| J4/J5 | ±1.553 | ±1.571 |
| J6 | ±2.967 | ±2.880 |

The Gazebo runtime test can only read the zero state: this build exposes no
arbitrary static joint setter. Arbitrary-state Gazebo runtime equivalence
remains **BLOCKED**; the SDFormat conversion result is not a runtime result.
Gazebo also logs that Bullet Featherstone does not create the mimic
constraints.

## 4. RQ4 — gripper identity is still split

- The model defines finger-origin separation = master `gripper` command, with
  closed gap 0 and open 0.1 m. The MJCF uses the same equalities (±0.5).
- `1127-20` starts and ends at raw ≈0.2 and reaches 93–99 during grasp; this is
  the opposite direction to the canonical own-real dataset, which starts and
  ends near 0 and opens positive. The inverted-gripper mapping is used for
  `1127-20` and gives opening 0.0007…0.0993 m.
- The system profile's comment claims a physical gap of 25.4…126.53 mm, but
  this KIC task did not measure it. The model's zero closed gap and that claim
  are not reconciled.
- The measured contact pad is 55.25 × 20.85 mm; the MJCF boxes cover
  54 × 20 mm. This is a model approximation, not a calibrated contact surface.
- The 103.08 mm caliper value has no recorded measurement definition. It is
  `AMBIGUOUS`; it is not the URDF limit and was not used to widen it.

Physical gripper calibration is `NOT_VERIFIED`.

## 5. RQ5 — historical reconstruction and remaining gap

`1127-20` is now reconstructed to **K1**:

- 20 / 20 episodes, 9,600 / 9,600 frames;
- 0 frames below the base plane;
- 0 recorder/firmware-envelope violations;
- K1 reference FK vs MuJoCo: 28,800 link samples, max 4.32e−7 m / 8.37e−7 rad;
- benchmark suites `kic-kinematic-consistency-v1` and
  `kic-historical-reconstruction-v1` both pass their declared thresholds.

This does **not** close the sim-to-real gap:

- **K2 BLOCKED:** no independent historical pose/object observation, no
  verified camera extrinsic + time sync for `1127-20`.
- **K3 BLOCKED:** no confirmed control mode, action timing or session initial
  state. Replaying measured states would be
  `RECORDED_STATE_TRACKING_REFERENCE`, not command reproduction.
- The recorder provenance for `1127-20` is still inferred, not verified.
- The `1127-20` action/state gap is real and load-dependent; action is not a
  drop-in measured state.
- Physics/contact differences (X-002) are outside this experiment and remain
  with GSH.

## 6. Claim ledger

| Claim | Status | Grade | Evidence |
|---|---|---|---|
| The reference raw recorder mapping is `RANGE_M100_100` + calibrated degrees + 0.0995 m gripper stroke | SUPPORTED | S | exact first-frame match to `own-real-...-000004`; provenance calibration |
| `1127-20` uses the same arm mapping | SUPPORTED UNDER ASSUMPTIONS | C | same schema/robot_type; no recorder manifest; applied as INFERRED |
| `1127-20` arm columns are degrees | NOT SUPPORTED | S | 3,287 firmware violations and 1,352 below-base frames in the sampled data |
| `1127-20` is unphysical under any sign convention | NOT SUPPORTED | A | normalized mapping gives 0 below-base frames; sign search is not a substitute for unit mapping |
| Joint signs are uniquely identified | NOT SUPPORTED | A | 16 plausible candidates under firmware+base constraints |
| Zero offsets are uniquely identified | NOT SUPPORTED | A | 30 tested; 26 inside firmware/base (6 zero baselines) → 20 non-zero alternatives |
| URDF and MuJoCo are kinematically equivalent on the shared chain | SUPPORTED UNDER ASSUMPTIONS | S | 4.74e−7 m / 8.89e−7 rad max; same upstream geometry |
| Gazebo runtime is equivalent for arbitrary states | NOT TESTED | D | only the zero state was readable |
| The gripper physical gap is calibrated | NOT SUPPORTED | C | no measurement definition; model offset unresolved |
| K2 independent historical pose is verified | NO | D | no independent observation |
| K3 command replay is verified | NO | D | command semantics unconfirmed |
| Real-robot safety is verified | NO | D | no real robot access in this task |
