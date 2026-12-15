# Acceptance — jcheng-research

> Status: **pass (L0 only)** — v0.1.0, 2026-12-06.
> Operator: `JerichoCheng`. Reviewer: `pending`.
> This report covers repository structure and document gates only. It accepts no
> research or hardware claim: 28 investigation reports exist (26 drafts, 2
> self-reviewed only) and 29 experiment records, but none has been
> independently reviewed. The newest
> drafts — nanoAstra, the JCR-MMR-002 historical experience mining/integration report,
> the analysis-scene replay reference, Xiaomi-Robotics-U1, the sanitized JCR-MMR-002-AGX
> instruction-grasp absorption, the ERCS JCR-MMR-002 event stream and the 5090
> π₀.₅/RL-token + AGX Thor records — add no accepted conclusion; the JCR-MMR-002-AGX
> reference numbers are the delivery docs' own, not re-run, the 5090 audit is
> static reading only (no training, no weights loaded, no metric reproduced),
> and the nanoAstra headline is a paused simulation-only protocol.

## 2026-12-11 batch (drafts)

Offline or MuJoCo simulation only; no robot, camera, DDS domain or motion. None
of these rows is an accepted claim.

| Item | Recorded outcome | Status |
|---|---|---|
| DTC-CRM contact envelope ([#53](https://github.com/JCHENG-Robotics/jcheng-research/pull/53)) | H1 5/6 groups contact and lift; H2 slip 0.49–0.53 mm; H3 falsified at 7.12 mm vs 0.4 mm; H4 falsified (−3 mm arm → 0.005 mm tray); wedge failure 2.45 mm above the slot floor | draft; single engine; Gazebo diverges |
| PiPER X kinematic identity ([#54](https://github.com/JCHENG-Robotics/jcheng-research/pull/54)) | K1 normalized-arm reconstruction passes (9,600/9,600 frames); K2 independent historical pose verification blocked by missing independent observations and unverified camera extrinsics/time sync; K3 command replay verification blocked by unconfirmed control mode, action timing and session initial state | draft; evidence on unmerged feature branches |
| OCM Generation-1 ([#58](https://github.com/JCHENG-Robotics/jcheng-research/pull/58)) | L2 frozen-scene simulation; B3 median final tray error 0.677 mm vs B0 4.425 mm over 10 pairs; all 12 Benchmark v2 decisions fail; C5 rejected | draft; in review; simulation only |

No hardware, camera, calibration or deployment evidence is added by this batch.

## Retention and tray precollection (2026-12-08, synced 2026-12-10)

Protocol and data checks only; no new physical result is accepted here.

| Item | Recorded outcome | Status |
|---|---|---|
| PiPER retention data audit | 57 recorded grasps, 52 replay-eligible, 0 independently labelled, 56 unresolvable; 10+10 gate fails | data gate not met; no `result.md` |
| Label gate v2 | duplicate trials counted once; dev/val-only feasibility; ≥30 distinct paired frames with p95 ≤33.3 ms and max ≤50 ms; lift + 1.0 s primary metric | accepted as a rule set; not exercised on real labels |
| P01 first-positive packet | runbook, manifest template, two-labeler sheet and sync tool with self-tests; no capture | not captured (no session authorization); P01 uncounted |
| Tray acceptance round 3 | 0 formal `blind_real` trials; performance `not_evaluable`; readiness 0/0/0 `not_met`; regression 2/2 true negatives | inconclusive |
| MVE-2 precollection | 3/3 constructed cases, 19/19 mixed-denominator fixture, nine MVE-1 artifacts byte-identical to `b4fcb43` | pass for the importer only |

The prior formal tray scorer still has zero scoreable blind trials. None of
these rows supports a performance, reliability or hardware claim.

## Offline experiment results (2026-12-07)

The [HexaShell run](experiments/20261207-hexashell-transfer/result.md) supports mock task semantics only (40/40 normal and 28/28 special-case classifications). The [tray scorer](experiments/20261207-piper-tray-acceptance/result.md) has zero scoreable formal blind trials; its 2/2 regression negatives are separate. The repository-level L0 gate retains its original scope.

## 1. Scope

Claims covered:

- the required document set, investigation protocol, report template and output
  directories exist;
- no `LICENSE` is present while the ecosystem license review is open;
- no secrets, model weights, recorded data or files larger than 5 MB are tracked;
- the repository contains dated draft reports and experiment records, without
  accepting their conclusions.

Not covered: any technical conclusion, any accuracy or latency number, any
hardware behaviour.

## 2. Gate results

| Gate | Command | Level | Result | Evidence |
|---|---|---|---|---|
| Repository gate | `bash scripts/check_repo_gate.sh` | L0 | pass | local run 2026-11-30; CI job `research-gate` |

## 3. Verified claims

| Claim | Level | Evidence |
|---|---|---|
| Document set, protocol, template, output directories present | L0 | gate output |
| No `LICENSE` while the review is open | L0 | gate output |
| No secrets, model weights, recorded data, files > 5 MB tracked | L0 | gate output |
| 28 dated reports (26 drafts, 2 self-reviewed only) and 29 experiment records (18 with `result.md`) are present with indexes | L0 | `reports/README.md`; `experiments/` |

## 4. Not verified

| Item | Reason | Risk |
|---|---|---|
| Any research conclusion | 28 reports, none independently reviewed; conclusions are author-assigned grades | A draft must be reviewed before its conclusions are cited. |
| Any hardware claim | The repository has no robot hardware path | Cannot arise here; must be accepted by the owning repository |
| Compute-host measurements (AGX Orin, laptop) | Recorded in experiments, not robot validation and not task-success results | Must not be cited as hardware or product validation |
| Report accuracy | Draft reports only; reviewer pending | A draft must be reviewed before its conclusions are cited elsewhere |
| JCR-MMR-002-AGX instruction-grasp numbers on hardware | The delivery docs report detection 99.83% and wrist verification 93.7%, but the repository only absorbed sanitized docs; nothing was re-run and no weights/datasets are present | The numbers are the delivery team's, not independently reproduced here |
| 5090 π₀.₅/RL-token + AGX Thor behavior | Static read-only audit of an untracked working tree; no training, weight load or metric reproduction | The record is a code-reading note, not a measured result |
| nanoAstra headline results | 17.8% is the paused protocol and simulation-only; closed-loop 11.2%/12.9% use a simulated H20 latency model; no real-robot experiment or ablation | Do not cite as a manipulation result |
| The 64/101 analysis replay as real-robot evidence | The replay is MuJoCo simulation with an analysis scene variant; the checked-in default scene differs (124x82x45 mm box, 25 mm pads) and the 44 mm analysis box is not the measured 42.93 mm | The 64/68 count is a sim replay result, not hardware |

## 5. Limitations

- **Public repository.** External reproduction and third-party review are
  possible; the repository still makes no hardware or product claim.
- **Single-account organization.** Branch protection requires the `research-gate`
  status check and blocks force-push and deletion, but cannot require an
  approving review; self-approval is impossible on GitHub. Any exception must be
  written down.
- **Self-assessed grades.** Evidence grades in the reports are assigned by the
  author. They become citable only after the reviewer line is signed.
- **Draft backlog.** Twenty-seven reports are drafts or self-reviewed only, and several contain S-grade
  measurements from compute hosts; draft status is not acceptance and does not
  make a product or robot claim.
- **No runtime path.** Nothing in this repository is validated on the robot, and
  nothing here may be cited as robot validation.

## 6. Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| Operator | `JerichoCheng` | 2026-11-25 | local gate run |
| Documentation sync | ZCode agent | 2026-12-06 | gate re-run only; no research acceptance |
| Documentation sync | ZCode agent | 2026-12-10 | gate re-run only; no research acceptance |
| Reviewer | `pending` | — | — |
