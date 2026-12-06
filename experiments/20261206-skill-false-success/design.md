# MVE-0 — does independent physical verification reduce false success?

> Status: **pre-registered design; NOT RUN.** Date: 2026-12-06.
> Report: [reports/20261206-skill-contract-generation1.md](../../reports/20261206-skill-contract-generation1.md).
> No robot session is authorized by this design.

## 1. Hypothesis

A skill result that requires an **independent physical observation** of its
postcondition has a lower false-success rate than a result that maps a
`COMPLETED` execution to success.

The null hypothesis is that the two classifications have the same false-success
rate on the sample.

## 2. Baseline

The baseline is the command-completion classifier: a skill is counted successful
when the execution layer reports `COMPLETED`. This is the failure mode observed
on 2026-12-01, when the tray place commands completed and the tray was not
seated.

The treatment is the Generation-1 result model: `execution` and `physical` are
separate; success requires a non-simulated, independently observed physical
outcome. For `manipulation.place` the independent observation is a seating
check (top or side view); for `manipulation.pick` it is a close-travel plus
lift/retention observation; for `precision.insert` it is
`verification.verify_insertion`.

## 3. Variables

| Type | Variable |
|---|---|
| Independent | Classifier: command-completion vs execution+physical |
| Controlled | Skill, binding, cell, tool, object, target, operator, observation source |
| Dependent | False success (primary), success, failure, unknown, latency |
| Blocking | Object/pose family, trial index, operator |

The two classifiers are computed on the **same** trial records; no trial is run
twice for the two arms.

## 4. Environment and sample

- A supervised PiPER X cell session with a measured cell/tool, a real binding
  and a per-session operator authorization.
- A pre-registered number of attempts per skill; the exact N is fixed before
  the session and is not changed after seeing the result.
- Every attempt records: target, command outcome, measured outcome, independent
  observation, operator note, failure code, unknown flag.
- No synthetic, mock or replay record is included in the physical sample.

Without a session, this experiment cannot run; the design is the deliverable.

## 5. Metrics and acceptance

| Metric | Definition | Acceptance |
|---|---|---|
| False-success rate | `command says success AND independent observation says failure / all attempts` | The treatment rate is lower than the baseline with the pre-registered confidence procedure |
| Physical verification rate | `physical == verified / attempts` | Reported, not a pass criterion |
| Unknown rate | `unknown / attempts` | Reported; a high unknown rate is a negative result for the observation |
| Failure detection rate | Injected/observed failures classified failed | Reported |
| Latency | Invocation to independent verdict | Reported |

The sample size and the confidence procedure are fixed before the session. If
the sample is too small, the result is **Inconclusive**, not a pass.

## 6. Failure criteria

- The independent observation cannot be acquired for a pre-registered fraction
  of attempts.
- The observation and the operator disagree beyond a pre-registered bound.
- A safety stop, latch or unknown state occurs; the session stops and the
  affected attempt is recorded as unknown, not dropped.
- The cell moves or the camera reference shifts; the run is invalidated.

## 7. Logging and rollback

- Logs: one JSON/JSONL record per attempt, a session log and the operator's
  notes; no raw image or bag is committed.
- Rollback: stop the session, disarm, leave the cell in the documented safe
  state; the experiment has no software rollback because it does not change a
  runtime.
- Evidence: a result report with the pre-registered protocol, the sample, the
  failures and the limitations.

## 8. What would falsify the hypothesis

A treatment false-success rate equal to or higher than the baseline, or a
treatment unknown rate so high that the physical claim is unusable. In that
case the conclusion is that independent verification did not reduce false
success under this protocol, and the observation must be redesigned.
