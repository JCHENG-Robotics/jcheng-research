# Skill contract, replay and cross-embodiment: a Generation-1 research record

> Report status: **draft** (draft | reviewed | superseded). Date: 2026-12-06.
> Author: JCHENG Robotics (automated research session). Reviewer: pending.
> Decision this informs: whether the Generation-1 skill contract, traditional
> offline providers and replay corpus are a sound basis for offline provider
> development and for planning a hardware validation, or whether the contract
> must change first.
> Research boundary: offline only. No robot session, no motion authorization, no
> private plan, no model weights and no raw dataset were used. The `jcheng-skills`
> Generation-1 branch (PR #2) is measured as a branch, not as merged `main`.

## 01. Executive Summary

The Generation-1 contract **does** decouple skill semantics from the robot
configuration at the contract and mock level: ten definitions bind unchanged to
a 5-DoF and a 6-DoF mock profile, and four gripper-dependent skills are rejected
explicitly on an arm-only profile. That is a statement about declarations and
tests, not about a physical robot. **(B for the contract claim; C for any
hardware implication.)**

The traditional provider reproduces the ecosystem's own historical values: the
five-point rigid fit matches the reference to floating-point tolerance, the
four side-contour frames classify as seated 68 px / rim 44 and 24 px / empty
0 px, and the three close-travel records classify as 58.1 mm good and 54.1 /
47.1 mm bad. The replay report is 8 match, 0 regression and 4 replay-only
records. This improves regression coverage for three skill IDs
(`precision.align`, `verification.verify_insertion`,
`verification.verify_grasp`); it does not cover the other seven. **(B for the
executed replay result; C for the general coverage claim.)**

The strongest false-success signal is observational, not experimental: on
2026-12-01 the tray place commands returned `COMPLETED` while the operator
confirmed the tray was not seated. The result model separates execution from
physical outcome, so that case is classified failed. One case is not a
controlled experiment. **(C for the causal claim.)**

A fair traditional-vs-learned comparison and a measured cross-robot adaptation
cost are **not available**: learned and hybrid providers are not admitted and no
hardware transfer exists. **(D for both as research conclusions.)**

The main risk is that the contract can create false confidence if a consumer
ignores the physical field, and that the replay corpus is small, PiPER-specific
and dominated by verification skills. The next useful experiment is not a new
model; it is an independent physical-verification baseline that measures the
false-success rate with and without a separate verification step.

## 02. Research Questions

The Generation-1 directive asks five questions:

1. Can the skill contract decouple manipulation semantics from the robot
   configuration?
2. Can historical manipulation experience improve the coverage of skill
   regression verification?
3. Can traditional, learned and hybrid providers be compared fairly under the
   same skill semantics?
4. What is the actual modification cost of cross-robot transfer?
5. Can independent physical verification reduce false success?

Sub-questions that make them answerable:

- Q1: Do the same definition, invocation and result documents validate against
  more than one embodiment profile without editing the definition? Are
  incompatible skills rejected explicitly rather than silently downgraded?
- Q2: How many historical records can be reconstructed with a typed invocation,
  a provenance chain and a recorded outcome? How many are comparable to a
  current offline provider?
- Q3: Do the providers share the same inputs, outputs, units, frames, success
  criteria and failure codes? Is there a pre-registered metric and a sample?
- Q4: Which artefacts change per robot: definition, binding, provider,
  calibration, cell, tool, safety case?
- Q5: Is there a case where a command completed and the physical outcome was
  false? Does the result model classify it as failure? Is there a controlled
  comparison?

Constraints: no hardware authorization, no DDS/device path, public repository
data only, no model weights, no private plan, and a single working session. The
deliverable is a graded research record and a minimal experiment design, not a
hardware claim.

## 03. Current System Analysis

The Generation-1 branch (`jcheng-skills` PR #2, commit `ca4e1ea`) adds:

| Artefact | What exists | Evidence |
|---|---|---|
| Skill definitions | 10 atomic skills: pick, transport, move_to_pose, place, align, insert, verify_insertion, verify_grasp, verify_retention, retreat | `skills/**/*.yaml`, `registry/skills.yaml` |
| Providers | `mock.geometric` (L1), `traditional.geometric` (L2), `replay.recorded` (L4); learned/hybrid declared only | `registry/providers.yaml` |
| Traditional algorithms | Five-point rigid fit, clearance admission, depth/side verdicts, close-travel band | `src/jcheng_skills/traditional.py` |
| Replay | 12 records, a manifest, a `replayed` status and a regression report | `replay/`, `src/jcheng_skills/replay.py` |
| Consumer | A resolve/invoke/fail-closed port; a local reagent-transfer reference flow | `src/jcheng_skills/consumer.py`, `tests/test_reagent_transfer_flow.py` |
| Evidence | 207 tests, gate pass, 8 replay matches, 0 regressions | `evidence/20261206_gen1_offline/` |

The source ecosystem is unchanged:

- `jcheng-system` `c35fc1f` owns `ExecuteMotion`, the lease, safety and the stop
  latch. The 2026-12-01 evidence is one supervised pick/place at `3a23816` and
  a later tray retry at `1a960f1` where the place did not seat.
- `jcheng-perception` `9fb3910` owns `five_point_align.py`,
  `slot_zone.py`, `side_slot_check.py` and `insert_servo.py`. The five-point
  translation was 0.9/1.9 mm against an operator annotation; the side check
  separates down from not-down but has no lateral estimator.
- `jcheng-applications` `4d474f9` owns the recipe/tree runner and `GatewayPort`.
- `jcheng-scenarios` `aa2d211` owns the `reagent_transfer` goal and success
  conditions.
- `jcheng-devices` `e9be887` records ArmPi Ultra as 5-DoF, PiPER X as 6-DoF and
  AR5/JCR-MMR-002 as 7-DoF vendor data with no local unit.
- `jcheng-learning` `963aa47` holds HXM/HXE runs and a `SkillIntent` policy
  adapter; no learned provider is admitted.

## 04. Research Methodology

This is an engineering research record, not a literature-first review. The
primary sources are the ecosystem repositories at pinned commits, their tests,
and the historical evidence files. The method:

1. Read the definitions, registries, schemas and provider code at the pinned
   SHAs; do not trust README summaries.
2. Re-run the offline reference algorithm on the historical inputs and compare
   the numeric output with the recorded values.
3. Reconstruct historical invocations into typed records with source commit,
   path, file hash and capture command; replay them against the current
   provider.
4. Run the cross-embodiment matcher over three bindings (5-DoF + gripper,
   6-DoF + gripper, 5-DoF arm-only).
5. For the false-success question, use the 2026-12-01 case as an observational
   unit and state the missing controlled comparison.

What was read in full: the Generation-1 source, tests, schemas, replay records,
the system evidence READMEs, the perception lab docs and the device profiles.
What was read only as a summary: the HXM/HXE research report (used as related
work, not as a primary source for this record). No external paper was central
to the engineering questions; that is a limitation of this record, not a claim
that the literature is empty.

Exclusion: raw images, raw datasets, private plans and any hardware session.

## 05. Literature Review

A full external literature review was not performed for this engineering
record. Two in-ecosystem studies are directly relevant:

- **HXM/HXE historical experience mining** (`jcheng-research`
  `reports/20261203-hxm-historical-experience.md` at `3bb92e5`): on the JCR-MMR-002
  corpus, classical CV beat neural action models at the h8 horizon and ACT
  underfit. This is evidence that "learned" is not automatically better, and
  that a learned provider must be compared on a fixed, pre-registered corpus.
  It does not establish a general provider ranking. **(B for that corpus.)**
- **CogACT2 assessment** (2026-12-03): a 12.2 GB fp32 model with no fine-tune
  code or pretrained weights, behind a much larger reported training set, is not
  a deployable PiPER policy. This supports treating a learned provider as a
  contract-first, evidence-gated addition rather than a default. **(B for the
  artefact facts; C for the transfer judgement.)**

The skill-abstraction and behavior-tree literature is not reviewed here; the
contract is evaluated against the ecosystem's own ownership boundaries, not
against a claim that skills are a novel research contribution.

## 06. Repository Investigation

### 6.1 `jcheng-skills` Generation-1

- The registry admits `mock`, `traditional` and `replay`; a static
  `provider_modules` map replaces dynamic imports (`src/jcheng_skills/provider_modules.py`).
- `traditional.py` uses only the standard library. Its `_rigid_fit` is the 2-D
  Procrustes solution; on the historical points it matches the perception
  reference to floating-point tolerance (`tests/test_traditional.py`).
- The replay provider checks the raw file hash against the manifest, the
  canonical record hash against the invocation, and the record's skill/binding
  target. A tampered record is rejected (`tests/test_replay.py`).
- The consumer resolves one version/binding/provider, validates the result and
  downgrades a late return to `unknown`; it does not orchestrate
  (`src/jcheng_skills/consumer.py`).
- The package remains ROS/DDS/device/network-free; the no-hardware and
  dependency tests pass.

### 6.2 `jcheng-system`

`grasp_mve.py` contains the close-travel gate and the open-loop place. The
2026-12-01 evidence records a good 58.1 mm grasp and a seated box, and the
later retry records 58.1/57.8 mm grasps but a tray that missed the slot. The
`COMPLETED` place result is not a seated tray; that is the key observational
unit for Q5.

### 6.3 `jcheng-perception`

`five_point_align.py` provides the reference rigid fit; `side_slot_check.py`
separates down from not-down but has no lateral estimator. The 2026-12-05
five-point run on the hand-seated frame reports 0.9/1.9 mm translation and a
5.24 mm per-point residual at a 2 mm tolerance. The difference matters: a
translation number and a shape residual are not the same metric.

### 6.4 Applications, scenarios, devices, learning

Applications owns the recipe/tree runner and the gateway port; it has no skill
consumer. Scenarios owns the task goal. Devices records the 5/6/7-DoF facts.
Learning holds historical runs and a `SkillIntent` adapter, which is a policy
action chunk, not a skill contract. None of these is a second skill authority.

## 07. Comparative Analysis

| Question | Mock | Traditional | Replay | Learned / hybrid |
|---|---|---|---|---|
| Same skill semantics | Yes (fixture) | Yes (geometry) | Yes (record) | Declared only |
| Can claim `succeeded` | No | Only from a supplied measurement | No (`replayed`) | Not admitted |
| Physical action observed | No | No | Historical only | Not admitted |
| Comparable on the same invocation | Yes | Yes | Yes | No implementation |
| Evidence class | mock | offline | replay | — |

The traditional and replay providers are comparable to each other on the same
reconstructed invocation, and the report does that for 8 records. A fair
traditional-vs-learned comparison is **not** possible: there is no learned
runner, no model provenance and no pre-registered metric. The mock is not a
third algorithm; it is a fixture and must not enter the comparison.

## 08. Critical Findings

1. **Contract decoupling is real at the declaration level, not yet at the
   robot level.** Ten definitions bind unchanged to 5-DoF and 6-DoF mock
   profiles; the arm-only profile rejects four gripper skills. This proves the
   schema is not hard-coded to a vendor or joint count; it does not prove a
   real 5-DoF arm can execute the path. **(B / C.)**
2. **Replay coverage is narrow.** 12 records, 8 comparable, 4 replay-only.
   The comparable set covers three skills (`align`, `verify_insertion`,
   `verify_grasp`); pick, transport, move_to_pose, place, insert, retention and
   retreat have no traditional comparison. **(B for the executed report; C for
   the coverage claim.)**
3. **The five-point translation and residual are different metrics.** The
   historic translation is 0.9/1.9 mm but the per-point residual is 5.24 mm. A
   skill that reports only translation could pass a 2 mm check while the shape
   fit fails. **(B.)**
4. **A completed place is not a seated tray.** The 2026-12-01 retry is a
   counter-example to any consumer that maps `COMPLETED` to success. **(B for
   the record; C for the general false-success claim.)**
5. **Close travel is not retention.** 58.1 mm is the reference good close, yet
   the object can still slide or the place can miss. The close-travel band is
   device/object-specific. **(B for the system evidence; C for the retention
   inference.)**
6. **Side-view seating is not lateral alignment.** The classifier separates
   down from not-down; no lateral estimator produced a usable signal. A
   `seated` verdict is not a centred tray. **(B.)**
7. **The arm-only rejection is explicit.** The binding does not declare the
   four gripper skills; resolution fails instead of silently downgrading. That
   is the desired cross-embodiment behaviour. **(A, code and test.)**
8. **No learned provider can be compared yet.** The absence is a design gap,
   not a negative result about learned methods. **(D.)**

What would change the conclusions: a real 5-DoF/6-DoF binding with a measured
cell and a supervised trial; a retention observer; a learned provider on the
same replay corpus; a controlled false-success experiment with a pre-registered
sample.

## 09. Engineering Applicability

The contract is usable **now** for offline provider development, replay
regression and applications contract tests. It is not usable as a hardware
capability claim.

| Fit | Assessment |
|---|---|
| Architecture | Strong: one motion authority, one task owner, one measurement owner; the consumer is a port, not an orchestrator |
| Migration effort | Low for offline providers; high for hardware (measured cell, tool, binding, provider, safety case) |
| Compute cost | Negligible: standard library only; no GPU |
| Maintenance cost | Low: static provider map, deterministic hashes, no runtime service |
| Safety risk | Low offline; the risk is a consumer that ignores `physical` or treats `replayed` as current |
| Rollback | Revert the PR; no production dependency or lock change |

The production applications adapter is blocked on an `jcheng-interfaces`
proposal. That is the correct dependency direction: the skills schemas are
repository-local and must not become a de facto contract by accident.

## 10. Recommended Approach

**Recommended:** keep the Generation-1 contract offline and use it as the
provider-development and regression layer. Adopt the traditional provider as
the reference implementation for the four algorithms it covers. Use the replay
report as the benchmark input, not as a hardware result. Do not admit a learned
or hybrid provider until a model-provenance contract, a policy adapter and a
fixed-corpus comparison exist.

**Alternatives:**

- A single monolithic skill definition per task: rejected because it would move
  task success and orchestration into skills.
- A hardware-first provider: rejected because no session/authorization exists
  and a stop path is a prerequisite.
- A learned-first provider: rejected because there is no learned runner or
  provenance, and HXM shows learned is not automatically better.

**Not recommended:** treating a mock or replay success as a physical success;
using a five-point translation as a substitute for the per-point residual;
using close travel as retention; using a side-contour seated verdict as lateral
alignment.

## 11. Experimental Design

The record proposes three minimum viable experiments; none is run here. The
first is written in
[experiments/20261206-skill-false-success/design.md](../experiments/20261206-skill-false-success/design.md).

| MVE | Hypothesis | Baseline | Metric | Status |
|---|---|---|---|---|
| MVE-0 false success | An independent physical verification step reduces the false-success rate compared with command completion alone | Command `COMPLETED` mapped to success | False-success rate on a pre-registered sample | Designed, not run |
| MVE-1 retention observer | A perception-owned in-hand observation can classify retained/not-retained with a useful detection rate | Operator observation | Detection rate, unknown rate, latency | Not designed (blocked on an observer) |
| MVE-2 provider comparison | Traditional and a learned provider can be compared fairly on the same replay corpus | Traditional | Match/regression, false success, unknown rate | Not designed (blocked on a learned provider) |

An unrun experiment is not a completed experiment.

## 12. Limitations & Uncertainties

- No hardware session; every conclusion about a physical robot is unverified.
- The replay corpus is small (12 records), PiPER-specific and dominated by
  verification skills; the 4 replay-only records are incomparable.
- The five-point record is an operator annotation, not an automatic detection.
- The side-contour thresholds are session-specific; the camera must not move.
- The mock profiles are fixtures, not measured robots.
- No external literature review was performed; the HXM/HXE report is used as
  related work, not as a general provider ranking.
- The Generation-1 branch is an open PR, not merged `main`; the measurements
  are branch measurements.
- The false-success claim is observational (one case), not a controlled
  experiment.

## 13. References

| Source | Revision / date | What was read |
|---|---|---|
| `jcheng-skills` Generation-1 PR #2 | branch `feat/gen1-offline-skill-library-20261206`, commit `ca4e1ea`, 2026-12-06 | Source, schemas, tests, replay records, docs |
| `jcheng-skills` main before the branch | `adcf70d`, 2026-12-05 | v0.1.0 scaffold for comparison |
| `jcheng-system` | `c35fc1f`, 2026-12-06; evidence `3a23816` (2026-12-01) and `1a960f1` (2026-12-01) | Evidence READMEs, `grasp_mve.py`, `PIPER-MAINLINE-STATUS.md`, `CHANGELOG.md` |
| `jcheng-perception` | `9fb3910`, 2026-12-06 | `LABELME_TRAY_POSE.md`, `five_point_align.py`, `side_slot_check.py`, `slot_zone.py` |
| `jcheng-applications` | `4d474f9`, 2026-12-03 | `model.py`, `runner.py`, `gateway.py`, docs |
| `jcheng-scenarios` | `aa2d211`, 2026-12-03 | `reagent_transfer/*` |
| `jcheng-devices` | `e9be887`, 2026-12-06 | `registry/identity.yaml`, `registry/devices/*.yaml` |
| `jcheng-learning` | `963aa47`, 2026-12-06 | `inference/skill_intent.py`, HXM/HXE run indexes |
| `jcheng-benchmark` | `f71d9ac`, 2026-12-06; PR #13 | Suite format, `BENCHMARK_PROTOCOL.md`, the new skill replay suite |
| `jcheng-research` HXM report | `3bb92e5`, 2026-12-06 | `reports/20261203-hxm-historical-experience.md` (summary) |

Source record: [references/datasets-benchmarks/jcheng-skills-generation1.md](../references/datasets-benchmarks/jcheng-skills-generation1.md).

---

Evidence grades: **S** reproduced on this system · **A** direct primary source or
code · **B** credible indirect evidence · **C** inference from existing evidence ·
**D** unverified hypothesis.
