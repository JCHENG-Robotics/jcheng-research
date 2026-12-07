# MVE-0 side-view reproduction — 2026-12-07

Script: `jcheng-perception` `scripts/side_slot_check.py` at
`7a496cf84fc38b06231abc9cf4a55cf38980ffb0` (run from a local copy; the
script needs only numpy + OpenCV).

Reference: `servo_session/runs_20261205/side_ref.json` (session calibration,
2.65 px/mm). Images: `servo_session/runs_20261205/`.

Command shape:

```bash
python3 side_slot_check.py --image <frame>.png --reference side_ref.json
```

| Frame | Covered span (px) | Drop (px) | Centre vs reference | Width vs reference | SEATED | Exit |
|---|---:|---:|---:|---:|---|---:|
| `side_empty.png` | — | 0 | — | — | False (empty) | 3 |
| `sideA.png` | 238 | 24 | +6.23 mm | −38.14 mm | False | 3 |
| `sideB.png` | 302 | 44 | +5.47 mm | −13.97 mm | False | 3 |
| `side.png` | 339 | 68 | +0.00 mm | +0.00 mm | True | 0 |

The 0/24/44/68 px drops reproduce the four `jcheng-skills` replay records
exactly (`rec.insertion.side-empty/rim24/rim44/seated-20261205`). The four
frames share one session, one empty-slot reference and one contour predicate;
they are calibration observations, **not four independent executions**, and
the seated frame is the calibration reference itself. They are therefore not
counted in the MVE-0 attempt denominator.

The check does not assess lateral seating: the script's output records
`lateral_assessed: false`. The 12-06 side-depth runs are a different tool
(`side_depth.py`) and a different reference (`seated_20261206.json`); they are
reported separately in the attempt register.
