# TrayBench `v7.2.0` safety audit remediation & verification protocol · 28 December 2026

This archive extends [2026-12-26](../20261226-traybench/README.md) with the 2026-12-28 safety audit remediation (**`v7.2.0`**, Batches 1–4 plus `D1` and `E3`–`E6`), targeted live fault-injection and safety-gate verification, and the first post-audit fixed-policy single-arm four-slot hardware regression.

## Strict separation of cohorts

Thirty-eight stress-loop JSONL rows recorded across 12 runs on 27–28 December 2026 are archived in [verdicts.csv](data/verdicts.csv) and separated into three non-comparable cohorts so reliability rates are never pooled across mismatched states:

1. **`pre_audit_v714` (`B01`–`B07`, 23 rows):** Runs executed on 27 December and early 28 December prior to applying the audit remediation patches (including `B01`–`B03` against a stale pre-restart twin service, `B04`–`B05` top-camera `anchor` drift rejections, and `B06`–`B07` multi-cycle runs ending on pickup yaw aliasing).
2. **`fault_injection_v720` (`B08`, `B11`, `B12`, 3 rows):** Deliberate live safety-gate and fault-injection tests on `v7.2.0`:
   - `B08`: Starting a stress loop while the arm intentionally held a tray in hover (`80.8 mm`) to confirm immediate B4 refusal without motion.
   - `B11`: First B3 harness run after physical `B1` insertion succeeded; the external test harness raised an assertion mismatch on `agent_action_allowed` (leaving the tray physically seated in `B1` and unmodified on-disk records intact).
   - `B12`: Reusing the seated `B1` record from `B11`, injecting `ok=False`, `seating_verified=False`, `failure_code=SEATING_UNCONFIRMED`, `motion_prohibited=True` through the production governance helper, then letting unmodified `run_stress_loop` execute the real zero-motion static seating re-capture, re-issue governance, retrieve the tray, and zero all six axes.
3. **`fixed_v720` (`B09`–`B10`, 12 rows):** Unmodified fixed-policy single-right-arm four-slot cycles under `v7.2.0` after physical isolation of the retired left-arm path:
   - `B09`: 4 deterministic sequential cycles (`A1 -> A2 -> B1 -> B2`).
   - `B10`: 8 shuffled four-slot cycles (2 per slot) with randomized pickup return poses inside the safe box.

## Audit remediation scope (`v7.2.0`)

- **Batch 1 (A2, A3, A4, B3, B4):** Removed automatic `hover_continue` and transport-timeout resends; raised HTTP client motion timeout to `240 s` (outliving the `170 s` executor cap); mapped empty failure reasons to `UNKNOWN_ERROR` and low gripper widths to `PAYLOAD_UNVERIFIED`; fixed `multi_real.execute` import order for hover-only execution; added `_apply_static_seat_heal` and `_load_healed_return_record` with strict `target` / `attempt_id` / `cycle_id` matching; required explicit human-confirmed `resume_hover: true` (rejecting automated `cycle_id` callers) whenever the gripper holds a tray (`60–95 mm`).
- **Batch 2 (A1):** Added per-CAN-interface `flock -n` locking in the host-to-Orin command wrapper so every host process shares one kernel-managed lock inherited by the motion script.
- **Batch 3 (C1, C5–C7):** Removed all left-arm control, telemetry, UI, and dual-arm orchestration paths from TrayBench so software controls only the right arm; added `station_gate.py` (`l3.0-safety-check-v2`); enforced fail-closed completion, exception checkpointing, and missing-vision-offset rejection in the L4 orchestrator/SDK. Physical isolation of the other arm is now an explicit site requirement.
- **Batch 4 (B2 Phase 1):** Instrumented `_move_to` and `_move_path` in both Orin executors (`arm2-tray-slots`, `arm2-tray-return`) to record `max_tracking_error_deg` (record-only; no online threshold abort yet) and updated matching SHA-256 digests on host and Orin after backing up prior scripts.
- **D1 & E3–E6:** Unified segmentation runtime mode to `shadow` across example env, control script, and systemd unit (unconfigured library default remains `off`); bumped default `RELEASE_VERSION` to `v7.2.0` and updated changelog/README/return-box docstrings; enforced a `600 s` TTL on human hover-resume records.
- **Batch 5 (B1, intentionally deferred):** Restoring the stricter top-camera drift gate (`1.35 px` median / `1.65 px` max) was intentionally held back because live measured drift on 28 December was `1.49–1.52 px`; re-calibration must precede enabling Batch 5.

## Public data dictionary (`data/verdicts.csv`)

| Field | Meaning |
|---|---|
| `record` | Sequential ID (`S001`–`S038`) in chronological file and cycle order |
| `cohort` | `pre_audit_v714`, `fault_injection_v720`, or `fixed_v720` |
| `batch` | De-identified run index (`B01`–`B12`) |
| `cycle` | 1-indexed cycle number within that run |
| `slot` | Target slot: `A1`, `A2`, `B1`, or `B2` |
| `insert_ok` | `yes` if insertion completed and passed verification, otherwise `no` |
| `seating_verified` | `yes` if fail-closed seating check passed, otherwise `no` |
| `return_ok` | `yes` if tray return to pickup area succeeded, otherwise `no` |
| `zero_ok` | `yes` if six-axis zero reset succeeded, otherwise `no` |
| `self_heals` | Number of bounded self-healing events recorded in this cycle |
| `cycle_wall_s` | End-to-end wall-clock duration in seconds for completed cycles (blank if stopped early) |
| `outcome` | `completed`, `preflight_hover_reject`, `other_insert_fail`, `hover_hold_manual_stop`, or `harness_assertion_abort` |

## Privacy and reproducibility boundary

Source code, robot bridge scripts, camera extrinsics, hostnames, LAN addresses, serial numbers, raw logs, model weights, and images remain outside this public research archive. Private artifact digests are listed in [sources.sha256](logs/sources.sha256); every public table can be recounted directly from [verdicts.csv](data/verdicts.csv).
