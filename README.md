# jcheng-research

**English** | [简体中文](README.zh-CN.md)

**2026-12-28 · NERO joint limits and speeds** — [NERO joint limits](experiments/20261228-nero-joint-limits/README.md) compares two AgileX NERO arms with the manual: six of seven controller angle ranges differ, J4 is limited to 180°/s where the manual says 225°/s, and moves repeated at an unchanged speed percentage run slower. Draft; one round trip per setting on each arm, no payload.

**2026-12-28 · TrayBench `v7.2.0` safety audit remediation & fixed-policy regression** — [TrayBench](experiments/20261228-traybench/README.md) archives 38 de-identified cycles across three cohorts (`pre_audit_v714` 16/23, targeted `fault_injection_v720` gate checks, and `fixed_v720` **12/12** single-right-arm four-slot cycles, 0 self-heals, median 58.23 s), 191/191 offline tests passing, live A1/A4/B3/B4 safety-gate checks, phase-wise `max_tracking_error_deg` baselines, and `shadow` segmentation lock-in (Batch 5 drift gate `1.35/1.65 px` deferred pending re-calibration).

**2026-12-26 · TrayBench engineering audit, vision fixes & stress loops** — [TrayBench](experiments/20261226-traybench/README.md) archives the de-identified rename from the legacy LabTray naming, 15 automated stress-loop batches (47/61 full cycles completed; up to 26/27 in one batch), and Stage 1–3 fixes (unified fault-code parsing, `cycle_id`/`parent_attempt_id` lineage, leave-third-camera-out stereo check, A2 side-wall centering yielding 48/48 dev & 24/24 blind TP with 0 FP, and 147/147 offline unit tests passing).

**2026-12-25 · Fixed-policy four-slot study** — [TrayBench](experiments/20261225-traybench/README.md) archives 120 fixed-policy attempts across A1–B2 (112/120 pass, 114/115 descents field-verified seated, 0 FP; plus 2 disclosed camera-interference aborts) and summarizes same-day `v3`–`v4.4.2` revisions.

**2026-12-24 · Frozen experiment** — [TrayBench](experiments/20261224-traybench/README.md) reviews 38 tray placement records and explains why seven A2 attempts were missing from the original summary.

**2026-12-22 · Frozen hardware case** — [PyRUA-PiPER-X](experiments/20261222-pyrua-piper-x/README.md) documents a green-on-red placement and six separate verifier outputs.

**Investigation workspace for the JCHENG Robotics ecosystem.** Literature review,
technology selection, root-cause analysis and pre-registered experiment design for
the ArmPi Ultra platform. This repository produces **reports and decisions, not
runtime code**: nothing here is imported by, shipped to, or executed on the robot.

> Status: **Experimental** — v0.1.0 as of 2026-12-06; counts refreshed
> 2026-12-11. The repository contains the investigation protocol, the report
> template and the output-directory contract, plus **28 dated investigation
> reports and 29 experiment records** (18 with `result.md`; the rest are
> design-only or replay/evidence directories). Recent drafts
> cover nanoAstra (simulation-only, paused protocol), the JCR-MMR-002 historical
> experience mining/integration report (CV beats neural at h8; ACT underfit),
> the reproducible analysis-scene replay (64 picked / 68 placed, per-episode
> identical to 2026-12-03), Xiaomi-Robotics-U1, the sanitized JCR-MMR-002-AGX
> instruction-grasp delivery (detection 99.83%, real robot unverified), the
> ERCS JCR-MMR-002 event stream, the 5090 π₀.₅/RL-token + Jetson AGX Thor
> deployment records (a read-only working-tree audit: no training, no weights
> loaded, no metric reproduced), and PixelCodePolicy (a frozen-SHA source
> review plus a retention MVE whose data gate is unmet). Earlier drafts cover
> Contact Harness, Mibot-RUA / RoboDojo, Eden, RoboUniverse-10K, SmolVLA
> TensorRT, Manifold AI WorldScape and time quality / clock domains. **Every
> report remains a draft with the reviewer pending; none is accepted as a
> technical, product or hardware claim.** The repository is public and sits
> outside the runtime dependency graph.
> English canonical; the Chinese README is a translation.

---

## 2026-12-11 batch — offline and simulation drafts

Offline or MuJoCo simulation only; no robot, camera, DDS domain or motion was
used. None of these records is reviewed or accepted as a technical, hardware or
product claim.

- **DTC-CRM contact envelope** ([PR #53](https://github.com/JCHENG-Robotics/jcheng-research/pull/53),
  [result](experiments/20261208-dtc-crm-contact-envelope/result.md)): offline
  MuJoCo 3.17 with a measured 128 × 86 × 44 mm tray and a 129 × 87 mm slot
  (0.5 mm clearance per side). Contact and lift hold in 5/6 groups (H1), hold slip is 0.49–0.53 mm (H2), but the
  7.12 mm transport error falsifies the 0.4 mm H3 bound and a −3 mm arm
  correction moves the tray only 0.005 mm (H4 falsified). Insertion is a wedge
  failure 2.45 mm above the slot floor. Single engine; pad collision geometry
  approximated; Gazebo diverges (X-002). Draft, reviewer pending.
- **PiPER X kinematic identity** ([PR #54](https://github.com/JCHENG-Robotics/jcheng-research/pull/54),
  [result](experiments/20261208-kic-kinematic-identity/result.md)): read-only
  diagnostics. K1 normalized-arm reconstruction passes (26,033/26,127 reference
  states; 9,600/9,600 frames valid for `1127-20`). K2 (independent historical
  pose verification) is blocked by missing independent pose/object observations
  and unverified camera extrinsics and time sync for `1127-20`. K3 (command
  replay verification) is blocked by unconfirmed control mode, action timing
  and session initial state. The batch also records the
  G1.1/G2R and G1.2 lineage/bimanual diagnostics. Evidence is pinned to
  unmerged feature-branch commits. Draft.
- **OCM Generation-1** ([PR #58](https://github.com/JCHENG-Robotics/jcheng-research/pull/58),
  [report](reports/20261208-ocm-generation-1.md)): L2 frozen-scene MuJoCo
  report. RGB-D feedback B3 lowers the median final horizontal tray error from
  4.425 mm (B0) to 0.677 mm over 10 paired cases (9/10 improve), but all 12
  Benchmark v2 decisions fail and C5 insertion stays rejected. Review found a
  missing contact guard; revision `868e196` closes it and preserves every
  measured trial. Simulation only; draft, in review.

The metadata counts rise to 28 reports (26 drafts, 2 self-reviewed only) and 29
experiment records (18 with `result.md`). No report has an independent review.

## Retention and tray precollection (2026-12-08, synced 2026-12-10)

All numbers below come from offline, read-only audits of existing records. No
robot, camera, DDS domain or motion was used, and none of it is a new physical
measurement.

- **PiPER retention MVE** ([PR #49](https://github.com/JCHENG-Robotics/jcheng-research/pull/49)):
  57 recorded PiPER grasps, 52 with continuous frames and measured state, 4 with
  static images and logs only, 1 excluded by `studio_edits`; **0 independently
  labelled** and 56 unresolvable. The 51/51 DTC observation replay is not a
  retention replay, and the 10+10 data gate fails. No `result.md`, no C
  generation; B stays the offline baseline and the decision is to collect and
  independently label data.
- **Label gate v2:** duplicate physical trials (same video hash, overlapping
  window) count once; feasibility counts dev/val only and confirmation holdout
  only; camera-bus sync needs ≥30 distinct paired frames with p95 ≤33.3 ms and
  max ≤50 ms; the primary metric is lift + 1.0 s with place outcome separate; a
  closed-but-not-lifted trial is an observability sample, not a negative.
- **P01 first-positive packet** is prepared (runbook, manifest template,
  two-labeler sheet, sync-statistics tool with self-tests) but was **not
  captured**: no session authorization was available, the only dry run was
  synthetic, and P01 stays uncounted.
- **Tray acceptance round 3** ([result](experiments/20261207-piper-tray-acceptance/result.md)):
  0 formal `blind_real` trials, performance `not_evaluable`, readiness 0/0/0
  `not_met` against the pre-registered 20/20/10; the P03/P04 regression stays
  2/2 true negatives and 7 partition-scoring tests pass.
- **MVE-2 precollection** ([PR #52](https://github.com/JCHENG-Robotics/jcheng-research/pull/52)):
  the importer validates capture-time sources, traceable clock conversions,
  side-depth calibration, per-frame depth sequences and duplicate episode ids;
  3/3 constructed cases and the 19/19 mixed-denominator fixture pass, and the
  nine MVE-1 artifacts remain byte-identical to `b4fcb43`.

Every item remains a draft or an inconclusive record; no review is recorded.

## Offline experiment results (2026-12-07)

The [HexaShell mock baseline](experiments/20261207-hexashell-transfer/result.md) accepted 40/40 nominal cases over four device/layout groups. The [EvoVLA-inspired gate](reports/20261207-evovla-stage-evidence.md) is formally inconclusive; the [tray acceptance workflow](experiments/20261207-piper-tray-acceptance/result.md) has zero formally scoreable blind trials.

## 1. Why this repository exists

Investigation work in this ecosystem has the same failure modes as code: a
conclusion is cited without its source, a mock result is remembered as a
hardware result, a paper's abstract is mistaken for its evaluation, or a
"verified" claim loses the command and date that produced it. The repository
fixes the process instead of trusting memory:

- **[AGENTS.md](AGENTS.md)** is the owner's binding research protocol — primary
  sources, paper and repository review, critical comparison, project fit,
  minimum viable experiment, evidence grades S–D, report outline.
- **[templates/research-report.md](templates/research-report.md)** is the fixed
  13-section report skeleton derived from that protocol.
- **`reports/`, `experiments/`, `references/`** make the three artefacts
  (conclusion, execution, source) separate and individually traceable.

The protocol applies **only inside this repository**. Routine code, build and
deploy work follows the ecosystem root `AGENTS.md` and each product
repository's own rules.

## 2. Scope and boundary

| Item | This repository |
|---|---|
| Layer | **Research** — outside L0–L4 and OPS; no runtime repository depends on it |
| Inputs | the ecosystem repositories, their evidence, published literature, the owner's questions |
| Outputs | `reports/*.md`, `experiments/*/`, `references/<theme>/*.md` |
| Executes on the robot | No |
| Hardware access | `none` — no device, DDS, serial, camera or bus access |
| Runtime dependency | None, in either direction; product repositories must not import from here |
| Forbidden | motion commands; DDS participation; copying vendor code or firmware; model weights, bags or raw video; secrets; private plan material (`MASTER_PLAN_V3_PRIVATE.md`) |
| Claim authority | None. A report can recommend a decision; it cannot accept a hardware claim for another repository |

## 3. Repository layout

```text
jcheng-research/
├── AGENTS.md                  # the investigation protocol (binding, this repo only)
├── README.md / README.zh-CN.md
├── ROADMAP.md                 # milestones and their exit criteria
├── CHANGELOG.md               # Keep a Changelog 1.1.0
├── ACCEPTANCE.md              # what is verified in this repository (L0 only so far)
├── LICENSE-REVIEW.md          # license status and third-party material rules
├── VERSION
├── templates/
│   └── research-report.md     # 13-section report skeleton
├── reports/                   # one report per investigation (index: reports/README.md)
├── experiments/               # one directory per minimum viable experiment
├── references/                # source records by theme (index: references/README.md)
│   ├── system/                # jcheng-system: safety, arbitration, motion
│   ├── perception/            # jcheng-perception: vision, depth/TF, fusion
│   ├── mobile/                # jcheng-mobile: LiDAR, SLAM, Nav2
│   ├── ops/                   # jcheng-ops: probes, watchdog, self-healing
│   ├── manipulation/          # jcheng-manipulation: VLA, grasp, arm control
│   │   └── papers/            # local PDF copies
│   └── datasets-benchmarks/   # cross-cutting: datasets, benchmarks, rules
├── scripts/
│   └── check_repo_gate.sh     # local and CI gate
└── .github/workflows/ci.yml   # research-gate
```

## 4. Requirements

- `bash`, `git`, `grep`, `find` — the gate is the only executable artefact.
- Optional: `python3` for analysis notebooks or scripts inside an
  `experiments/<id>/` directory.
- No ROS, no GPU and no robot access are required to work in this repository.

## 5. Quick start

```bash
git clone git@github.com:JCHENG-Robotics/jcheng-research.git
cd jcheng-research
bash scripts/check_repo_gate.sh     # must print "Repository gate OK"
```

Starting an investigation:

```bash
cp templates/research-report.md reports/$(date +%Y%m%d)-<slug>.md
mkdir -p experiments/$(date +%Y%m%d)-<slug>/{data,logs}
```

## 6. Output contract

**Reports** — `reports/YYYYMMDD-<slug>.md`, one per investigation. The themed
view is [reports/README.md](reports/README.md); files stay flat and date-named.

1. Start from the template; keep the 13-section order.
2. Every key conclusion carries an evidence grade: **S** reproduced on this
   system, **A** direct primary source or code, **B** credible indirect,
   **C** inference, **D** unverified hypothesis.
3. Every external claim links its source; every source record is also listed in
   `references/` with URL/DOI, version or commit SHA, and access date.
4. A failed bound stays failed. Synthetic, mock and replay results are never
   presented as hardware validation; unrun experiments are never described as
   completed.
5. State the research boundary (tools, permissions, time, material) whenever it
   limited the conclusion.

**Experiments** — `experiments/YYYYMMDD-<slug>/` containing `design.md`
(hypothesis, baseline, variables, environment, metrics, acceptance and failure
criteria, logging, rollback), `data/`, `logs/`, and `result.md` when run.

**References** — `references/<theme>/<slug>.md`; one file per source group, with
DOI or URL, version, publication or commit date, and what was actually read
(full text, abstract only, code at a given SHA). Record when access was partial.
Themes mirror the product repositories — `system/`, `perception/`, `mobile/`,
`ops/`, `manipulation/` — plus the cross-cutting `datasets-benchmarks/`. File a
source under the theme of its primary consumer and cross-link it from the other
theme's README instead of duplicating it. Local PDF copies go to
`references/<theme>/papers/YYYYMMDD-<slug>.pdf`; check the license and keep the
5 MB gate in mind. Index and filing rules:
[references/README.md](references/README.md).

**What never enters git**: raw recordings, model weights, vendor source or
firmware, third-party confidential material, secrets, and the private plan.

## 7. Validation status

| Claim | Status | Evidence |
|---|---|---|
| Required document set, protocol, template and output directories exist | Verified (L0, 2026-11-30) | `scripts/check_repo_gate.sh`, CI `research-gate` |
| No secrets, model weights, recorded data or files > 5 MB are tracked | Verified (L0, 2026-11-30) | same gate |
| Investigation reports exist with the 13-section structure and recorded sources | 28 reports: 26 drafts and 2 self-reviewed only, independent reviewer pending (2026-11-25 to 2026-12-08) | [reports index](reports/README.md) |
| Minimum viable experiments are pre-registered with design, data and logs | 29 records: 18 with `result.md`, 11 design-only or replay/evidence (2026-12-11) | [experiments](experiments/) |
| Any research conclusion | Draft, not reviewed (2026-11-30) | [reports/README.md](reports/README.md); no report is upgraded by this table |

There is no robot hardware path in this repository, so no L1–L5 robot result can
originate here. The AGX Orin and laptop runs recorded in some experiments are
compute-host measurements, not robot validation. Details and limitations:
[ACCEPTANCE.md](ACCEPTANCE.md).

## 8. Related repositories

| Repository | Relationship |
|---|---|
| [`jcheng-interfaces`](https://github.com/JCHENG-Robotics/jcheng-interfaces) | Contract authority; reports may cite its hash |
| [`jcheng-system`](https://github.com/JCHENG-Robotics/jcheng-system) | Privileged runtime; the only motion entry |
| [`jcheng-perception`](https://github.com/JCHENG-Robotics/jcheng-perception) | L3 perception |
| [`jcheng-mobile`](https://github.com/JCHENG-Robotics/jcheng-mobile) | L3 mobile base |
| [`jcheng-ops`](https://github.com/JCHENG-Robotics/jcheng-ops) | Operations and recovery |
| [`jcheng-manipulation`](https://github.com/JerichoCheng/jcheng-manipulation) | Frozen v1.0.0 baseline and design record |
| [`JCHENG-Robotics/.github`](https://github.com/JCHENG-Robotics/.github) | Governance, documentation standard, taxonomy |

This repository is public and listed in the repository taxonomy as a RESEARCH
workspace; it remains outside the runtime dependency graph.

## 9. License

MIT; see [LICENSE](LICENSE). Excerpts, figures and tables quoted from
third-party work stay under their owners' copyright and are not covered; see
[LICENSE-REVIEW.md](LICENSE-REVIEW.md).
