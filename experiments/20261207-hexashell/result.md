# MVE-0 result — tray seating: command completion vs independent observation

> Run 2026-12-07 (Australia/Perth) on the operator workstation. Offline
> read-only replay of the curated G0-R1 attempt register plus the four
> 2026-12-05 side-view frames. No robot, DDS domain, camera process or motion.
> Evidence grade **S** for the counts reproduced from the register and the
> four side-view checks; the physical labels themselves are historical
> adjudications, not a new measurement.
>
> Design: [design.md](design.md). Report:
> [20261207-hexashell.md](../../reports/20261207-hexashell.md). MVE-1:
> [../20261207-hexashell-transfer/result.md](../20261207-hexashell-transfer/result.md).

## Outcome

| Item | Result |
|---|---|
| Curated attempts | **14** (9 place attempts, 5 pick-stage) |
| Executed place attempts under criterion A | **6/6** report `COMPLETED` |
| Independently confirmed seated | **0** |
| Independently confirmed not seated | **5** (2 not inserted, 3 not seated) |
| **False successes** (A success, B not seated) | **5** |
| Unverified success (A success, B unknown) | **1** |
| Unknown / partial place | **2** (1 unverified success + 1 partial run) |
| Unassessable | **4** (2 refused place + 2 pick-only) |
| Confirmed-negative false-success rate | **5/5 = 100%** |
| False success over executed places | **5/6 = 83.3%** |
| False success over place attempts | **5/9 = 55.6%** |
| Judgeable rate over executed places | **5/6 = 83.3%** |
| Pre-registered 20 / 20 / 10 target | **not met** → **inconclusive** (0 seated / 5 not seated / 6 unknown-or-invalid) |

The case-level finding is strong: **every judgeable executed place is a false
success under the command-completion criterion**. The rate estimate is
inconclusive because the archive has no independently verified seated attempt
and is far below the pre-registered sample.

## 1. Rules applied to the same records

| Classifier | Rule |
|---|---|
| **A** command completion | The attempt is a place attempt (`stage` complete/place) and its recorded execution status is `COMPLETED`. |
| **B** independent observation | Success only when the adjudicated ground truth is `VERIFIED_SUCCESS` (seated). `VERIFIED_FAILURE` is failure. `UNKNOWN` / `UNASSESSABLE` is evidence insufficient. |
| False success | A success and B not seated. |
| Judgeable | A and B both have a verdict. |
| Pick stage | A pick-only attempt; excluded from the place denominator. |

The two classifiers are computed on the **same** register rows; no attempt is
run twice.

## 2. Case table

`A` = command completion; `FS` = false success. Source rows:
[data/mve0-cases.jsonl](data/mve0-cases.jsonl).

| Attempt | Stage | Execution | Ground truth | Case class | A | FS |
|---|---|---|---|---|---|---:|
| `A-20261201-P01` | complete | `COMPLETED` | `UNKNOWN` | evidence insufficient (author claims seated; overlay not independent) | ✓ | ✗ |
| `A-20261201-P02` | pick | `UNKNOWN` | `VERIFIED_FAILURE` | pick failure (close 47.1 mm, lift UNKNOWN, sag) | ✗ | ✗ |
| `A-20261201-P03` | complete | `COMPLETED` | `VERIFIED_FAILURE` | **not inserted** (tray slid out after release) | ✓ | **✓** |
| `A-20261201-P04` | complete | `COMPLETED` | `VERIFIED_FAILURE` | **not inserted** (not in the frame; not aligned) | ✓ | **✓** |
| `A-20261201-P05` | pick | `UNKNOWN` | `VERIFIED_FAILURE` | pick failure (close 54.1 mm; no raw session) | ✗ | ✗ |
| `A-20261204-P01` | complete | `COMPLETED` | `VERIFIED_FAILURE` | **not seated** (missed by 10 cm+; no side-view post) | ✓ | **✓** |
| `A-20261206-P01` | place | `REFUSED` | `UNASSESSABLE` | refused before insert (side view) | ✗ | ✗ |
| `A-20261206-P02` | place | `REFUSED` | `UNASSESSABLE` | refused before insert (empty mask) | ✗ | ✗ |
| `A-20261206-P03` | place | `COMPLETED` | `VERIFIED_FAILURE` | **not seated** (side depth dy −7.0 mm; `insert_ok: true`, `seated: false`) | ✓ | **✓** |
| `A-20261206-P04` | place | `COMPLETED` | `VERIFIED_FAILURE` | **not seated** (side depth dy −6.0 mm; `insert_ok: true`, `seated: false`) | ✓ | **✓** |
| `A-20261206-P05` | pick | `UNKNOWN` | `VERIFIED_FAILURE` | pick failure (descend UNKNOWN) | ✗ | ✗ |
| `A-20261206-P06` | place | `PARTIAL` | `UNKNOWN` | no final post verdict | ✗ | ✗ |
| `A-20261206-P07` | pick | `COMPLETED` | `UNASSESSABLE` | pick only; no place | ✗ | ✗ |
| `A-20261206-P08` | pick | `COMPLETED` | `UNASSESSABLE` | pick only; no place | ✗ | ✗ |

Case-class counts: `not_inserted` 2, `not_seated` 3, `evidence_insufficient`
1, `no_completed_place` 3, `pick_stage` 5.

## 3. Denominators

| Denominator | Value | Notes |
|---|---:|---|
| All curated attempts | 14 | The G0-R1 register. |
| Place attempts | 9 | Complete/place stage. |
| Executed places | 6 | Execution `COMPLETED`. |
| Confirmed not seated | 5 | All five are false successes under A. |
| Confirmed seated | 0 | No independently verified seated attempt. |
| Unknown / partial place | 2 | `P01` (author claim only) and `P06` (partial). |
| Unassessable | 4 | 2 refused place + 2 pick-only. |
| Pick-stage attempts | 5 | 3 failures, 2 completed pick-only. |

Rates (all with their denominator):

| Rate | Numerator / denominator |
|---|---|
| False success / executed places | 5 / 6 = 83.3% |
| False success / place attempts | 5 / 9 = 55.6% |
| False success / all attempts | 5 / 14 = 35.7% |
| False success / confirmed negatives | 5 / 5 = 100% |
| Unverified success / executed places | 1 / 6 = 16.7% |
| Judgeable / executed places | 5 / 6 = 83.3% |
| Judgeable / place attempts | 5 / 9 = 55.6% |
| B not-seated detection | 5 / 5 = 100% |
| B seated recall | 0 / 0 — **not estimable** (no positive) |

## 4. What the five false successes are

1. **`A-20261201-P03`** — place 1: hover/pre-insert/seat/open/retreat all
   `COMPLETED`; the tray slid out and ended on the table in front of the frame.
2. **`A-20261201-P04`** — place 2: all commands `COMPLETED`; the operator
   confirms the tray did not go in and is not aligned.
3. **`A-20261204-P01`** — soft-seat: 4/4 soft-seat steps `COMPLETED`; the
   report and PR plan disagree, and the researcher confirmed the tray missed
   the middle slot by 10 cm+. No side-view post.
4. **`A-20261206-P03`** — insert sequence `COMPLETED`, `insert_ok: true`;
   side-depth post says `seated: false`, `dy = −7.0 mm`.
5. **`A-20261206-P04`** — insert sequence `COMPLETED`, `insert_ok: true`;
   side-depth post says `seated: false`, `dy = −6.0 mm`.

Cases 4 and 5 are the clearest false-success signature: the executor's own
`insert_ok` is true while the independent side-view verdict is not seated.
`insert_ok` is computed from command text (`COMPLETED`), not from a seat
predicate.

The one unverified success, **`A-20261201-P01`**, is not counted as a false
success. The author README says the box was seated, but MVE-0B found the
committed overlay matches a model projection rather than the raw image, and
the seated/on-rim difference is below the image-feature ambiguity. It stays
`UNKNOWN`.

## 5. Independent-label assessment

The 2026-12-05 side-view set is the only place where the observation logic can
be reproduced from the committed images. Re-running
`jcheng-perception` `scripts/side_slot_check.py` on the four frames gives
0 / 24 / 44 / 68 px, exactly matching the four replay records; the seated
frame is the calibration reference. The full output is in
[data/side-view-reproduction.md](data/side-view-reproduction.md).

Those four frames are **not four attempts**: they share one session, one
empty-slot reference and one contour predicate, and the seated frame is the
reference itself. They are retained as calibration observations, not in the
attempt denominator. The four insertion replay records therefore collapse to
**one** source event, as the G0-R1 replay-independence audit found.

The independent labels used in the case table are:

| Attempts | Independent label | Independence |
|---|---|---|
| P03/P04-1201 | operator visual check in the evidence README | human check of the post-place image, separate from the command status |
| P01-1204 | researcher confirmation + top images; no side-view post | report/plan conflict resolved against the author claim |
| P03/P04-1206 | side-depth measurement + operator visual note | a measurement separate from `COMPLETED`; the same operator/author |
| P01-1201 | author README + auditor image review | not independent → `UNKNOWN` |
| P02/P05, P01/P02/P06-1206, P07/P08 | logs/README | no place verdict; not used as seating labels |

No attempt has two truly independent seating sensors. The 12-06 side-depth is
the strongest post-release measurement, but it is one calibration session with
the same operator.

## 6. Verdict and what would change it

**Verdict: inconclusive against the pre-registered 20/20/10 sample; the
case-level false-success finding is confirmed.**

- The treatment (require an independent observation) removes all five
  confirmed false successes: B reports 0 seated where A reports 6 successes.
- The archive has **0 confirmed seated** attempts, so B's seated recall cannot
  be estimated and the false-success rate cannot be bounded as a deployment
  gate. The negative class is the only populated class.
- The 20/20/10 target is not met (0/5/6 available). The result is registered
  as inconclusive, not a pass.

To change the verdict, a future session must produce, in one fixed cell and
tray specification:

- at least 20 independently confirmed seated placements;
- at least 20 independently confirmed not-seated placements (rim, offset, or
  not inserted), not near-duplicates from one session;
- at least 10 pre-registered invalid observations (occlusion, stale frame,
  calibration mismatch) to test the refusal path;
- two independent labels per case (for example side depth + operator, or a
  second view), with the label authors blind to A/B;
- a frozen manifest hash, camera/fixture version and label version before the
  holdout is read.

## 7. Denominator caveats (not counted)

The curated register is not a complete census. These cases are outside it and
are recorded, not silently added:

| Case | Execution | Independent label | Effect if counted |
|---|---|---|---|
| 2026-12-01 late-slot, close 56.6 mm | all place commands `COMPLETED` | operator: on the rim, not seated | +1 false success (6/7 executed) |
| 2026-12-05 `live2_place` | place `COMPLETED` | none; no post-release measurement | +1 unverified/unknown |
| 2026-12-06 full runs 5–11 | mixed | none for the final place state | unknown/unassessable; not in the 14 |
| 2026-12-04 missing runs 1/2 | — | — | the register itself may be 13–15+ |

The direction is robust to these omissions: adding them cannot produce a
confirmed seated case, and the late-slot case adds another false success.

## 8. Commands and input

```bash
cd jcheng-research/experiments/20261207-hexashell
python3 run_mve0.py \
  --register ../../../research_audit/G0-R1/01_ATTEMPT_REGISTER.jsonl \
  --out data
```

Input: `research_audit/G0-R1/01_ATTEMPT_REGISTER.jsonl`, SHA-256
`sha256:dcbb7209db2db35d24f994b0488cd85214c19787de03d359a6892fc65598e547`,
14 rows. The register is outside the research repository; only the redacted
derived table is committed.

Side-view reproduction (local images, read-only):

```bash
python3 side_slot_check.py --image servo_session/runs_20261205/side_empty.png \
  --reference servo_session/runs_20261205/side_ref.json
# ... sideA, sideB, side
```

## 9. Limitations

- The labels are historical adjudications, not a new blinded measurement.
- The 12-06 side-depth `dy` is the only post-release metric independent of
  `COMPLETED`, and it comes from one calibration session.
- The 2026-12-04 failure has no side-view post; the top images and the
  PR plan/researcher confirmation carry it.
- `insert_ok` is a command-text flag, not a seating predicate.
- The four 2026-12-05 side frames are calibration observations, not four
  executions; treating them as four trials would inflate the denominator.
- The register is curated and its own count is uncertain (13–15+).
- No physical motion was performed or authorized for this run.

## 10. Artifacts

- [run_mve0.py](run_mve0.py)
- [data/mve0-cases.jsonl](data/mve0-cases.jsonl) — 14 redacted case rows
- [data/mve0-summary.json](data/mve0-summary.json) — counts, denominators, rules
- [data/mve0-manifest.json](data/mve0-manifest.json) — input hash and rules hash
- [data/side-view-reproduction.md](data/side-view-reproduction.md) — four-frame check
