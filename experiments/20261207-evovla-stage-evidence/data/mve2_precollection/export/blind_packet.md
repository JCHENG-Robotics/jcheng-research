# MVE-2 blind observation packet

Episode: `piper-precol-001` · status: **template pending real frames**

This packet contains independent observation frames only. It does not contain candidate features, candidate verdicts, or a prior ground-truth label.

| Frame | Path | SHA-256 | Calibration | Time source |
|---|---|---|---|---|
| independent_000 | `servo_session/runs_20261205/seated_top.png` | `sha256:dc30e9ad5d95375fd2cafb419c31a5c5f7ce7a69ab75e5c6a29df6d2ee051ac1` | `calib_cell_to_top_20261130` | 2026-12-05T14:31:39.916230Z |
| independent_001 | `servo_session/runs_20261205/side.png` | `sha256:50199483c2e0a976c5b01b4fe1d4332bd7da36b08c792b281639d99e0ce691a7` | `side_ref_20261205` | 2026-12-05T14:53:43.983492Z |

## Label schema

| Label | Definition |
|---|---|
| `seated` | tray fully down in the target slot |
| `rim_blocked` | tray resting on the rim, not down |
| `lateral_offset` | tray at seating height but laterally offset |
| `wrong_slot` | tray outside or in a different slot |
| `rebound` | tray appears seated at release and moves out within 2 s |
| `unknown` | occluded, stale, conflicting or insufficient evidence |

## Instructions

- Use only the frames listed here; do not open candidate features, candidate verdicts or prior labels.
- Label the tray state after the release, not the command outcome.
- If the tray is occluded, the timestamps are unusable or the views disagree, choose unknown and note why.
- Return the completed blind_labels_template.json with reviewer and reviewed_at filled.

The blank label form is `blind_labels_template.json`.
