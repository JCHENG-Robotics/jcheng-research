# OCU Generation-1 — offline capability, retrieval and evidence

> Report status: **draft** (reviewer pending). Date: 2026-12-06.
> Author: OCU autonomous development session. Reviewer: pending.
> Decision this informs: whether the OCU Generation-1 offline capability is
> ready for a separately authorized real-robot validation session.
> Research boundary: offline only; no robot, DDS domain, device or hardware
> e-stop. Evidence grades S–D per this repository's protocol.

## 01. Executive Summary

OCU Generation-1 built five offline capabilities that did not exist at the
initial baseline, and ended one hypothesis with a negative result:

- a graded simulation execution ladder (L0 mock, L1 URDF-kinematic, L3 replay)
  with a refused L4 stub, a provenance-hashed cell scene, seeded perturbations
  and structured records;
- a leakage-safe dataset inventory/split layer and a pre-registered
  cross-episode retrieval experiment;
- a unified benchmark v2 manifest that consumes simulation and application
  records, with safety/contract/performance/research tiers;
- a ten-step mock task with a ten-case failure matrix and a bounded,
  operator-authorized recovery policy;
- a system fault-injection harness (14 cases) and a 500-cycle soak.

The retrieval experiment **falsified H1 in its tested form**: zero-order hold
beat cross-episode nearest-state retrieval at horizons 1 and 8 (arm MAE 0.0069
vs 0.1306 rad at h1; paired delta +0.1160 rad, 95% CI [+0.0650, +0.1744]).
Failure prediction and phase recognition are **NOT_READY** because the shipped
data has no failure or phase labels. No hardware claim is made.

The main risk is mistaking a green offline suite for deployment readiness. The
scene, camera pose and several safety semantics remain assumptions or open
findings; L2 Gazebo was SDF-validated but not launched; L3 replay used a
synthetic fixture.

## 02. Research Questions

1. Can the ecosystem execute a representative cell task entirely offline, with
   a declared evidence level at each rung?
2. Can historical experience beat a no-history baseline on a measured corpus?
3. Can one benchmark protocol compare simulation, application and learning
   outputs without inventing metrics?
4. Can task orchestration fail closed across the required failure classes and
   recover only within explicit bounds?
5. Do the system safety invariants hold under injected faults and a bounded
   soak?
6. Which conclusions are supported, which are not, and what remains blocked on
   hardware or missing labels?

Constraints: offline, no real motion, no public contract change, no Skills
repository modification, no paid compute.

## 03. Current System Analysis

Initial default-branch SHAs: system `c35fc1f`, simulation `17edc90`, learning
`963aa47`, benchmark `f71d9ac`, applications `4d474f9`, research `3bb92e5`,
interfaces `494a1eb`, scenarios `aa2d211`. Baseline tests: simulation 86/2,
learning 376/11 (after installing the declared `pyarrow`), benchmark 62,
applications 218/5, system 634; research and repo gates passed.

The audit found no backend abstraction in the ROS simulation engine (mock/gz
only), no replay backend, no cell shelf/slot, no perturbation API, no v2 run
manifest, no split manifest, no failure labels, no phase labels, and no
fault-injection harness beyond targeted tests. Details and line references are
in the Phase 0 capability matrix (`experiments/20261206-ocu-g1-audit/`).

## 04. Research Methodology

- Read-only repository audit with file/line evidence, then isolated worktrees
  from `origin/main`; no existing worktree, branch or the active Skills repo was
  modified.
- Baseline tests before changes; gates re-run after each change.
- One pre-registered experiment: episode-grouped split, validation-only `k`
  selection, frozen test protocol, three training subsamples, episode bootstrap.
- Engineering capabilities verified with deterministic unit/integration tests and
  structured evidence records.
- Negative and null results retained; NOT_READY recorded where labels are
  missing.

## 05. Literature Review

No external paper is used to support an OCU claim. The relevant prior work is
internal: HXM-20261202 (JCR-MMR-002 historical mining) and HXE-202603 (utilization,
vision/identity/action experiments). HXE already reported that vision did not
help action prediction and that JCR-MMR-002 state is a command cache. OCU-B01 tests a
different mechanism (cross-episode retrieval on measured PiPER data) and
confirms a related negative: short-horizon absolute-action prediction is
dominated by command persistence.

## 06. Repository Investigation

| Repository | Change | Test evidence | SHA |
|---|---|---|---|
| jcheng-simulation | offline ladder, cell scene/world, perturbation, smoke | 108 passed / 2 skipped; gate 117/7 | `b113e90` |
| jcheng-learning | inventory, split manifests, retrieval experiment | 384 passed / 11 skipped | `997320d` |
| jcheng-benchmark | unified v2 protocol, adapters, comparison, suites | 75 passed | `7d14a74` |
| jcheng-applications | 10-step task, failure matrix, recovery policy | 226 passed / 5 skipped | `2dc62c6` |
| jcheng-system | fault matrix, soak, findings | 638 passed | `8a59171` |
| jcheng-research | this report, protocol, result, plan | gate pending | (this commit) |

No file in `jcheng-interfaces`, `jcheng-scenarios`, `jcheng-devices`,
`jcheng-perception` or `jcheng-skills` was modified. A concurrent actor opened
`jcheng-benchmark` PR #13 during the audit; OCU did not touch that checkout's
branch or file.

## 07. Comparative Analysis

- **Mock vs kinematic:** the same task and seeds pass on both; the mock takes
  about twice the simulated time because of the first-order lag. This is a
  backend-consistency check, not a fidelity ranking.
- **Retrieval vs ZOH:** ZOH wins at both horizons and at every tested training
  size. The comparison is fair only for this metric and split; it does not rank
  "historical experience" in general.
- **HXE vs OCU-B01:** HXE used JCR-MMR-002 commanded state and wrist images; OCU-B01
  used measured PiPER state/action without images. Their numbers are not
  directly comparable, and neither is a task-success result.
- **v1 vs v2 benchmark:** v1 remains the runner for existing suites; v2 adds
  provenance and fail-closed tiers. Their results are not merged into one score.

## 08. Critical Findings

1. **H1 falsified in its tested form.** The negative is structural at 30 fps:
   the command is nearly piecewise constant. A future test should predict
   action deltas or phase-conditional successors, with a new protocol.
2. **Data labels are the binding constraint.** Every PiPER episode has
   `outcome=unknown` and no `labels.jsonl`; H2/H3 cannot be answered without a
   capture and labeling protocol.
3. **One session, one device, one scene.** Session/device/scene-held-out splits
   are NOT_APPLICABLE locally, not merely untested.
4. **L1 geometry is a declaration.** Table and tray dimensions are copied from
   existing assets; shelf, slot, camera pose and workspace are assumptions.
   The IK moved the targets inside the URDF reach envelope after the first
   scene attempt was unreachable.
5. **Six pre-existing system safety gaps remain** (reset bus-ok default,
   client-settable measured-state requirement, DDS runtime nodes without an
   `enable_motion` gate, no stop-on-shutdown, no hardware e-stop, process-local
   idempotency). They are reported, not silently changed.
6. **Contract-identity drift** exists in applications: constants report 0.6.0
   and a `>=0.8,<0.9` range with the 0.8.0 hash. The OCU fixture uses the same
   0.6.0 identity as the existing tests.
7. **Skills integration is blocked**, not delayed by OCU: there is no approved
   contract and the Skills task is active and separate.

## 09. Engineering Applicability

The offline ladder and benchmark can be used immediately for regression runs
and pre-hardware review. The ten-step task and recovery policy give a concrete
conformance target for a future skill executor. The fault harness can be extended
with the six findings once their semantics are approved. The retrieval result
argues against adding a nearest-state memory to the current short-horizon
controller; a phase-conditioned or delta-action design is the cheaper next test.

## 10. Recommended Approach

1. Keep L0/L1/L3 in CI as a fast offline gate; add an optional headless Gazebo
   smoke on a machine that can run it.
2. Capture a new PiPER holdout with phase and outcome labels before attempting
   H2/H3; do not synthesize labels.
3. Run the real-robot checklist in
   `20261206-ocu-real-robot-validation-plan.md` under a separate per-session
   authorization.
4. Resolve the applications contract-identity drift and the six system safety
   findings through the existing governance path before deployment.
5. Treat Skills integration as a new contract-first task after Generation-1.

Rejected for now: a larger learned model, cloud compute, a new simulation
repository, a parallel benchmark, and any automatic recovery of an
indeterminate motion.

## 11. Experimental Design (next)

A phase-conditioned retrieval experiment: same dataset and split, add phase
labels from a new capture, predict action deltas, compare against ZOH and a
state-only MLP, with the same episode bootstrap. Success requires a paired CI
excluding zero at h1 and h8. It is designed, not run.

## 12. Limitations & Uncertainties

- Seven test episodes and one operator session.
- L3 replay fixture is synthetic; no historical ArmPi recording is local.
- L2 Gazebo was schema-validated, not launched.
- The benchmark has no hardware suite and no multi-file dataset manifest.
- The mock failure matrix and soak cannot predict robot reliability.
- The cell scene is functional, not metrological.

## 13. References

Internal artifacts and commits:

- `jcheng-simulation` `b113e90`, `evidence/20261206_ocu_offline/`,
  `docs/OFFLINE_EXECUTION.md`.
- `jcheng-learning` `997320d`, `evidence/20261206_ocu_b01/`,
  `docs/ocu/B01-HISTORICAL-RETRIEVAL.md`.
- `jcheng-benchmark` `7d14a74`, `evidence/20261206_ocu_unified/`,
  `docs/UNIFIED_PROTOCOL.md`.
- `jcheng-applications` `2dc62c6`, `evidence/20261206_ocu_task/`,
  `docs/ocu/D1-OFFLINE-TASK.md`.
- `jcheng-system` `8a59171`, `evidence/20261206_ocu_faults/`,
  `docs/ocu/E1-FAULT-INJECTION.md`.
- HXM-20261202 and HXE-20261203 evidence in `jcheng-learning` worktrees; not
  re-run by OCU.
- Claim-evidence matrix:
  `experiments/20261206-ocu-b01-retrieval/claim-evidence-matrix.json`.
