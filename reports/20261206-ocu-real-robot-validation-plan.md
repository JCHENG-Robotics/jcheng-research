# OCU Generation-1 — real-robot validation plan

> Status: **not executed**. This plan is a checklist for a future, separately
> authorized session. Nothing here authorizes motion. The platform has no
> hardware e-stop, brake, encoder or self-collision model; the software stop
> latch is not an e-stop.

## 0. Entry conditions (all required)

- [ ] A new, explicit, per-session operator/Board authorization for each motion
      block; the OCU branch is reviewed and merged or a supervised build is
      frozen by SHA.
- [ ] Cell clear of bystanders; arm supported where a fall is possible; the
      operator has the physical disconnect within reach.
- [ ] One CAN writer; `piper_web`/capture stopped; gateway on the deployed
      contract/profile; `truth=measured`, `fresh=true`.
- [ ] Stop-path check passes before transport (hold at measured pose, no sag).
- [ ] A written abort condition and a named operator for the session.
- [ ] No automatic recovery of an indeterminate motion; an expired lease needs
      an explicit operator action.

## 1. Simulation-to-real geometry

| Check | Method | Pass criterion | Record |
|---|---|---|---|
| Table top height | caliper/measure against the sim 0.25 m | within 5 mm | measured value, photo |
| Tray outer size and pose | caliper + AprilTag/known rectangle | size within 2 mm, pose within 5 mm / 1° | pose, residuals |
| Shelf slot aperture | caliper | within 2 mm of 0.08 x 0.06 m | measured aperture |
| Workspace envelope | reach test at low speed, no contact | declared bounds contain the real reach | joint envelope |
| Target cube size | caliper | 0.04 m within 1 mm | measured |

The shelf, camera pose and workspace are current assumptions; this block is
what converts them into measurements.

## 2. Side-camera calibration and depth

| Check | Method | Pass criterion | Record |
|---|---|---|---|
| Intrinsics | chessboard, ≥20 views | reprojection RMS ≤ 1.5 px | RMS, K, distortion |
| Extrinsics vs base | fixed-point/known rectangle | position ≤ 5 mm, rotation ≤ 1° | T_base_cam |
| Depth scale | known-distance target at 0.3–0.6 m | scale error ≤ 2% | scale factor |
| Frame convention | RGB-D back-projection check | optical frame consistent | frame test |
| Occlusion behaviour | place a hand/opaque object | target marked invalid, no stale pose | log |

## 3. Gripper and insertion criteria

| Check | Method | Pass criterion | Record |
|---|---|---|---|
| TCP / jaw axis | touch pose + caliper | TCP within 3 mm; jaw axis within 2° | measured TCP |
| Close travel on the object | bus close-travel read | inside the declared band | raw counts |
| Grasp | lift 20 mm, hold 2 s | no slip; bus state matches | outcome |
| Insertion | descend at ≤0.02 m/s, release | seated within aperture; no tilt beyond 3° | depth, tilt, photo |
| Post-release | visual/operator check | object remains seated after retreat | photo/video ref |

A non-seated insertion is a failure even if the motion returned `COMPLETED`.

## 4. Offline algorithm transfer

1. Run the L1 waypoint sequence at reduced speed (≤0.05 m/s, ≤0.1 rad/s) under
   the normal lease/deadman/limits/stop latch.
2. Compare measured joint tracking with the L1 command: report RMSE and peak
   error; do not claim the simulation model is validated by a single run.
3. Run the same seeds/scene perturbations as the offline run; record placement
   error, cycle time and every abort.
4. Do not run the learned policy or the retrieval method: OCU-B01 was a negative
   offline result and no policy is authorized for motion.

## 5. Safety and stop validation

| Check | Method | Pass criterion |
|---|---|---|
| Stop path | stop during a short hold | hold + zero, confirmation `backend_confirmed` |
| Stop latency | timestamp at request and at hold | record p50/p95; no threshold claimed before measurement |
| Lease expiry | let a lease expire in flight | motion aborts/holds; no new motion without re-lease |
| Cancel | cancel an active step | no further command; latch blocks a new one |
| Unauthorized request | no lease / wrong scope | rejected before publish |
| Emergency path | **not testable as hardware e-stop** | record the absence; do not claim an e-stop |

## 6. Sim-to-real gap report

Record per run: command vs measured joint RMSE, TCP error, placement error,
cycle time, abort reason, stop latency, temperature/battery if available, and
the sim value from the matching seed. Report the difference; do not average away
failures.

## 7. Go/no-go

- **Go** only if every entry condition, the stop path, and the geometry block
  pass, and the operator signs the session record.
- **No-go** on any unexplained stop, any unauthorized publish, any stale state
  accepted as fresh, or any insertion claimed without a post-release check.
- A failed bound stays failed; do not relax a criterion after seeing the result.

## 8. Evidence

Store under the owning repository's evidence convention (system `e2e/reports/`
or PiPER cell session evidence). Do not copy raw video or credentials into a
public repository. Link the session authorization reference, the frozen build
SHA, the contract/profile hashes, and the operator sign-off.

**OCU makes no real-robot claim from this plan.**
