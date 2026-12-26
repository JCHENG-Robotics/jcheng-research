# Fixed-policy four-slot study protocol · 25 December 2026

Does a fixed control strategy with mid-descent re-authorization transfer across all four workbench slots while keeping post-release seating checks fail-closed? This record documents the 120-attempt fixed-policy evaluation (`l1.0-staged-reauth-v2`) completed on 25 December 2026 and separates it from the multi-revision engineering work (`v3`–`v4.4.2`) performed later the same day.

## Fixed-policy study design (`l1.0-staged-reauth-v2`)

The workstation places a transparent tray into four slots (A1, A2, B1, B2) with nominal short-axis clearance of `±0.265 mm` and long-axis clearance of `±0.615 mm`. Two control pipelines were held fixed throughout the 120-attempt window (24 December 21:56 to 25 December 14:59, zero code or configuration edits):

- **Staged mid-descent re-authorization (`staged_reauth_v2`, slots A1, A2, B1):** Closed-loop visual alignment at high hover (`z ≈ 81 mm`), staged descent pausing at `z = 51 mm` above the slot rim for a three-camera residual drift measurement, plan-hash verification and online replanning of the final descent segment, followed by a fail-closed multi-view seating check.
- **Legacy single-correction control (`legacy_single_correction`, slot B2):** Single visual correction at high hover followed by direct descent without a mid-descent re-authorization stop, paired with the same fail-closed post-release seating check.

### Accounting and verification rules

1. Identify the frozen code baseline (`l1-0-staged-reauth-v2-20261224.tar.gz`), the 120-run archive (`l1-0-staged-reauth-v2-120runs-20261225.tar.gz`) and the raw log files by their [SHA-256 digests](logs/sources.sha256).
2. Separate three states for every attempt: `motion_complete` (trajectory reached completion), `seating_verified` (automated fail-closed seating check passed), and `field_label` (independent on-site physical check after descent).
3. Split `full` attempts (starting from pickup) from `continue` attempts (resuming from hover with the tray already held). Divide passes by all attempts in each cell, including pre-descent aborts.
4. Keep externally voided runs transparent. Two A1 attempts during the window failed before descent because an external process disrupted the third-camera daemon. They were excluded from the 120-attempt target count (30 per slot) and archived separately; both are retained in [verdicts.csv](data/verdicts.csv) with `in_fixed_120=no` so readers can compute both the 120-attempt protocol denominator and the 122-attempt all-inclusive denominator.
5. Keep post-v2 revisions (`v3`–`v4.4.2`) and automated stress-loop batches in a separate section of [result.md](result.md). Do not pool multi-revision development runs with the fixed-policy study.

## Public data dictionary

| Field | Meaning |
|---|---|
| `record` | Sequential ID: `R001`–`R120` in frozen run-log order, plus `V01`–`V02` for externally voided camera-interference aborts |
| `slot` | Target slot: `A1`, `A2`, `B1`, or `B2` |
| `pipeline` | `staged_reauth_v2` (A1, A2, B1) or `legacy_single_correction` (B2) |
| `mode` | `full` starts with pickup; `continue` resumes from hover with the tray held |
| `motion_complete` | `yes` if the robot completed the placement trajectory, otherwise `no` |
| `seating_verified` | `yes` if the automated fail-closed post-release check passed, otherwise `no` |
| `field_label` | `seated` or `not_seated` from on-site physical inspection; `no_descent` when the attempt aborted before descent |
| `outcome` | `pass`, `abort_hover_deadband`, `abort_continue_target_mismatch`, `abort_place_settle_timeout`, `unconfirmed_field_seated`, `unconfirmed_rim_contact`, or `voided_external_camera_interference` |
| `in_fixed_120` | `yes` for the 120 fixed-policy protocol rows; `no` for the two externally voided rows |

## Privacy and reproducibility boundary

The public [CSV](data/verdicts.csv) retains only the nine de-identified columns above. Source code, robot control scripts, camera calibrations, hostnames, network addresses, operator identities, raw logs and camera media remain private. Authorized reviewers can verify the private archives against [sources.sha256](logs/sources.sha256). Public readers can recount every table entry from the CSV, but cannot independently re-inspect physical seating images.
