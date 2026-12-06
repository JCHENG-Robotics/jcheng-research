# jcheng-skills Generation-1 — source record

> Access date: 2026-12-06. Read for
> [reports/20261206-skill-contract-generation1.md](../../reports/20261206-skill-contract-generation1.md).
> The Generation-1 branch is an open pull request, not merged `main`.

## Primary source

| Field | Value |
|---|---|
| Repository | `JCHENG-Robotics/jcheng-skills` |
| Pull request | #2, `feat(skills): Generation-1 offline skill library` |
| Branch head | `feat/gen1-offline-skill-library-20261206` at `ca4e1ea` |
| Base `main` | `adcf70d1c050cf138cb1c6f3f58d9a9d71edc794` (v0.1.0 scaffold) |
| Read | source (`src/jcheng_skills/`), schemas, ten skill definitions, registries, replay records and manifest, tests, docs, evidence |
| Not read | no private plan, no raw dataset, no image, no model weight |

What the branch adds: the ten-skill catalog, `traditional.geometric`,
`replay.recorded`, a `replayed` result status, a consumer port, a
`reagent_transfer` reference flow and 12 replay records.

## Cross-repository sources

| Repository | Revision | What was read |
|---|---|---|
| `jcheng-system` | `c35fc1f5446040f80e2c4ca8eaccbff9c2fa2994`; evidence `3a23816a49d8852740d7be1b80fbca63cd69709b`, `1a960f113d9d032241a244e41c2d67ab76402610` | `deploy/piper-cell/grasp_mve.py`, evidence READMEs, `docs/PIPER-MAINLINE-STATUS.md`, `CHANGELOG.md`, `tests/test_grasp_mve.py` |
| `jcheng-perception` | `9fb39102d4f090c25fc69b31d409a3b893adb8f7` | `docs/LABELME_TRAY_POSE.md`, `docs/SLOT_TARGET.md`, `scripts/five_point_align.py`, `scripts/side_slot_check.py`, `scripts/slot_zone.py`, `scripts/insert_servo.py` |
| `jcheng-applications` | `4d474f9d9ea8ff6367aebd0771fe57809b95e825` | `src/jcheng_applications/model.py`, `runner.py`, `gateway.py`, `docs/ARCHITECTURE.md` |
| `jcheng-scenarios` | `aa2d2114a082b7ca4e1c9f665a1d7b65614485f5` | `scenarios/reagent_transfer/*` |
| `jcheng-devices` | `e9be887ccf1c1e73947ad90410eace590a0c66e5` | `registry/identity.yaml`, `registry/devices/hiwonder.armpi-ultra.yaml`, `agilex.piper-x.yaml`, `rokae.ar5l.yaml` |
| `jcheng-learning` | `963aa47` | `src/jcheng_learning/inference/skill_intent.py`, HXM/HXE run indexes |
| `jcheng-benchmark` | `f71d9ac`; PR #13 | `benchmarks/README.md`, `docs/BENCHMARK_PROTOCOL.md`, the new `skill-replay-agreement-v1` suite |
| `jcheng-research` | `3bb92e5` | `reports/20261203-hxm-historical-experience.md` (summary) |

## Key measured values (from the branch evidence)

| Value | Source |
|---|---|
| 10 skills, 3 providers, 3 bindings, 0 validation errors | `evidence/20261206_gen1_offline/validate.txt` |
| 26 compatibility pairs pass | `evidence/20261206_gen1_offline/compatibility.txt` |
| 207 tests pass; repository gate pass | `evidence/20261206_gen1_offline/pytest.txt`, `gate.txt` |
| Replay: 12 records; 8 match, 0 regression, 4 incomparable | `evidence/20261206_gen1_offline/replay.txt` |
| Five-point historical: dx −0.935 mm, dy −1.928 mm, yaw 0.185°, residual max 5.237 mm | replay record `rec.align.five-point-20261205`; `tests/test_traditional.py` |
| Side contour: 68 px seated, 44/24 px rim, 0 px empty | replay records; `docs/LABELME_TRAY_POSE.md` |
| Close travel: 58.1 mm good, 54.1/47.1 mm bad | replay records; system `CHANGELOG.md` |
| 2026-12-01 tray place: command `COMPLETED`, tray not seated | system evidence `1a960f1` |

## Limits of this record

- The branch is open PR #2; none of these values is merged `main`.
- The five-point record is an operator annotation, not an automatic detection.
- The replay records are small derived documents; the raw images are outside the
  repository.
- The 2026-12-01 system evidence is one supervised trial, not repeatability.
- No hardware session or motion authorization was used.
