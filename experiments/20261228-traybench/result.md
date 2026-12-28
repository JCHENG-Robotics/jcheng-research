# TrayBench `v7.2.0` results, hardware gate checks and limitations

**On 28 December 2026, after applying safety audit Batches 1–4 (`v7.2.0`) and physically isolating the unused arm, TrayBench passed 191/191 offline tests, passed all targeted hardware safety-gate checks (A1 lock refusal, A4 hover-only, B4 hover stop and browser confirm dialog, B3 `SEATING_UNCONFIRMED` static-retry healing into auto-return), and completed 12/12 fixed-policy single-right-arm four-slot cycles (3/3 per slot, 0 self-heals, median 58.23 s).**

## 1. Cohort recount (38 logged rows, 27–28 December 2026)

Every row in [verdicts.csv](data/verdicts.csv) is counted below; the three cohorts are never pooled.

### 1.1 Cohort summary

| Cohort | Batches | Rows | Completed | Non-completed breakdown | Cycle time (min / median / max) |
|---|---|---:|---:|---|---|
| `pre_audit_v714` | `B01`–`B07` | 23 | 16 (69.6%) | `other_insert_fail`: 3 (stale twin args); `preflight_hover_reject`: 4 (2 `anchor` drift, 2 pickup yaw aliasing) | `48.27 / 53.30 / 136.44 s` |
| `fault_injection_v720` | `B08`, `B11`, `B12` | 3 | 1 | `hover_hold_manual_stop`: 1 (`B08`, expected B4 abort); `harness_assertion_abort`: 1 (`B11`, test script bug post-insert); `completed`: 1 (`B12`, B3 healed with `self_heals=1`) | `18.08 s` (`B12` post-seat heal + return + zero) |
| **`fixed_v720`** | **`B09`–`B10`** | **12** | **12 (100.0%)** | **None (`0` failures, `0` self-heals)** | **`52.82 / 58.23 / 66.05 s`** |

### 1.2 Per-slot breakdown

| Slot | `pre_audit_v714` (ok / total) | `fault_injection_v720` (ok / total) | `fixed_v720` (ok / total) |
|---|---:|---:|---:|
| A1 | 4 / 6 | 0 / 0 | **3 / 3** |
| A2 | 3 / 5 | 0 / 0 | **3 / 3** |
| B1 | 4 / 5 | 1 / 2 | **3 / 3** |
| B2 | 5 / 7 | 0 / 1 | **3 / 3** |
| **Total** | **16 / 23** | **1 / 3** | **12 / 12** |

## 2. Offline regression and live safety-gate verification (`v7.2.0`)

- **Offline test suite:** `191 / 191` passed (up from `162` baseline prior to audit patches), including regression tests for transport-timeout non-retry, empty-reason fail-closed governance, kernel `flock` wrapper survival on wrapper death, repository-wide single-arm isolation scanning, `max_tracking_error_deg` recording, and the `600 s` hover-resume TTL.
- **Read-only service checks:** All four local services healthy; legacy left-arm watch endpoints return HTTP `404`; web UI HTML contains zero left-arm controls; `/health` reports `seg_mode: "shadow"`; safety check schema upgraded to `l3.0-safety-check-v2`.

| Audit item | Live hardware test performed | Observed result |
|---|---|---|
| **A1** Lock release | Sequential CAN-mode check, gripper open, and zero reset via web service | All returned `ok=true`; Orin `flock -n` probe returned `0` after every action |
| **A1** Cross-process refusal | Sent gripper-open via web server while twin server held the arm in active zero reset | Refused immediately (`result="refused"`, `tx=0`, lock-held reason); retry after reset succeeded (`ok=true`) |
| **A4** Hover-only | Precheck then hover-only execution to `B1` | Completed with zero `UnboundLocalError`, `trajectory_ok=true`, `failure_code="NONE"`, grip `80.8 mm`, `flock` freed |
| **B4a** Stress abort in hover | Started 1-cycle stress loop while holding tray (`80.8 mm`) in `B1` hover | Stopped in `1.08 s` (`returncode=1`, manual-hover-stop message), `0` self-heals, max joint delta `0.0°` |
| **B4b** Browser confirm dialog | Loaded updated UI, selected `B1`, clicked full execute: dismissed dialog 2, then repeated and accepted | Dismiss path showed manual-cancel message with max joint delta `0.0°`; accept path sent `resume_hover: true`, ran 2 corrections (`[-0.05, -0.02] mm`, `0.05°`), seated and released (`99.0 mm`), then returned and zeroed |
| **B3** `SEATING_UNCONFIRMED` heal | Marked freshly seated `B1` record `ok=False`, `SEATING_UNCONFIRMED`, `motion_prohibited=True` on disk and in memory; ran unmodified `run_stress_loop` | Real static seating endpoint confirmed seating (`1.1 s`); governance re-issued (`motion_prohibited=False`, `failure_code="NONE"`); automatic return to randomized pickup pose and six-axis zero completed (`16.38 s`, `return_ok=true`, `zero_ok=true`) |

Note on `B11`: The first B3 script run raised an internal assertion because production policy intentionally sets `agent_action_allowed=True` alongside `motion_prohibited=True` and `recovery_policy="auto_allowed:static_seat_retry"` for `SEATING_UNCONFIRMED`. No hardware fault occurred; the side-effect incremented the historical `preflight_hover_reject_total` counter from `20` to `21`.

## 3. Fixed-policy `v7.2.0` accuracy, tracking lag and segmentation status

### 3.1 Final pre-descent residual (`fixed_v720`, 12/12 cycles)

- Final closed-loop center residual: `|dx| <= 0.107 mm`, `|dy| <= 0.106 mm` across all 12 cycles.
- Final yaw residual: `|dyaw| <= 0.1005°` across all 12 cycles.
- Return-to-pickup pose stayed strictly within the configured safe box (`X: 314–332 mm`, `Y: -72 to -48 mm`, `yaw: 78°–93°`).

### 3.2 Phase-wise `max_tracking_error_deg` baseline (Batch 4, record-only, 0 missing phases)

| Insertion phase | Samples (`n`) | Min (°) | Median (°) | Max (°) | Motion regime |
|---|---:|---:|---:|---:|---|
| `approach` | 12 | `75.846` | `78.364` | `79.562` | Fast unloaded slew (controller rate-limited) |
| `carry` | 12 | `26.143` | `33.951` | `47.484` | Fast loaded transit |
| `lift` | 12 | `8.554` | `8.743` | `8.841` | Vertical lift from pickup |
| `retreat` | 12 | `4.019` | `4.436` | `5.065` | Fast upper retreat |
| `place_upper` | 12 | `1.529` | `1.671` | `1.970` | Upper vertical descent |
| `descend` | 12 | `1.154` | `1.261` | `1.337` | Pickup descent |
| `place` | 12 | `0.856` | `0.987` | `1.283` | Tight-clearance slot insertion |
| `retreat_clear` | 12 | `0.812` | `1.055` | `1.317` | Slow post-release clearance |
| `correct` | 24 | `0.145` | `0.178` | `0.238` | Fine hover alignment |

Single `B1` return-script sample (`arm2-tray-return`): `descend_slot=1.116°`, `lift_slot_clear=1.234°`, `lift_slot_upper=5.445°`, `carry_to_pickup=28.469°`, `place_pickup=1.317°`, `retreat_pickup=8.857°`. Because fast slew segments naturally exhibit large lag, Batch 4 Phase 2 thresholds must be configured per phase rather than globally.

### 3.3 Dedicated tray segmentation (`S2`) shadow evaluation summary

Offline grouped validation (`val_count=87`, `86` non-empty tray frames, `1` pure empty frame, `2` wrong-slot checks) showed `S2_phase` reaching `86/86` hit@IoU0.5 (`mean_iou=0.9373`, `empty_fp=0/1`, `wrong_slot_ok=2/2`, `p50=13.88 ms` GPU / `S2_onnx_phase`: `mean_iou=0.9371`, `p50=218.38 ms` CPU ONNX, PyTorch-vs-ONNX parity `mean_iou=0.98566`) versus `E0_phase` (`61/86`, `mean_iou=0.5774`). Because labels are primarily auto-generated and the validation set contains only `1` empty frame, live serving was locked to `shadow` mode (diagnostic only; does not alter 3D pose or seating verdicts).

## 4. Limits of the evidence and open items

- **Top-camera mount drift (Batch 5 deferred):** Measured top-camera median drift progressed from `1.06 px` (12-24) to `1.42 px` (12-27) and `1.49–1.52 px` (12-28), above the original `1.35 px` gate. The temporarily widened `2.0 / 2.3 px` gate remains active until the mount is inspected and re-calibrated, after which Batch 5 must be applied.
- **No software awareness of the retired arm:** Single-arm safety depends strictly on physical power-off or mechanical lockout of the other arm. Future simultaneous dual-arm power requires hardware zone interlocking rather than restoring legacy software dual-arm code.
- **Tracking-error protection not yet enforcing:** `max_tracking_error_deg` is logged only; setting per-phase stop thresholds and testing against a compliant obstacle on the bench remain open work.
- **Small fixed-policy sample size (`n=12`) & L4 boundaries:** Twelve clean cycles validate basic regression after `v7.2.0` remediation but do not establish long-run MTBF. L4 formal execution endpoints remain blocked pending real measured offsets and live right-arm state integration, and `B3` was validated via controlled fault injection (not yet observed spontaneously in `fixed_v720`).
- **Segmentation blind set & daemon access:** Promoting segmentation from `shadow` to `active` requires a manually labeled independent test set emphasizing empty slots, glare, occlusion, and adjacent slots, plus restricting the remote inference daemon bind/auth.
