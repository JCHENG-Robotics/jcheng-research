# TrayBench engineering audit, vision fixes & stress-loop protocol · 26 December 2026

This archive records the 26 December 2026 development trajectory of **TrayBench** (renamed from the earlier LabTray research prototype; prior archives [2026-12-24](../20261224-traybench/README.md) and [2026-12-25](../20261225-traybench/README.md) are renamed in place to preserve continuity) and documents the verification protocol for the three-stage engineering and perception fixes landed at `v7.1.4`.

## Scope and separation of evidence

1. **Multi-revision hardware stress loops (`v5.0`–`v7.1.3`):** Fifteen automated pick → insert → closed-loop align → seating check → randomized return → six-axis zero batches (61 logged cycles) were run on 26 December while iterating domain adaptation, self-healing, and continuation recovery. Because revisions changed between batches, these 61 rows are reported strictly as multi-revision development telemetry, not as a fixed-policy reliability score.
2. **Stage 1–2 engineering fixes (`v7.1.4`):** Offline unit and integration verification of:
   - Unified controller fault-code parsing (`"0000"`, `0`, `""`, `None` as normal; non-zero hex/int or malformed strings as hardware faults) and propagation into L3 governance and stress-loop gating.
   - Explicit `cycle_id`, `attempt_id`, and `parent_attempt_id` lineage across full, continuation, and return planning, removing unlinked slot-only fallback reads.
   - Guaranteed terminal-row JSONL logging across failures, network exceptions, and interrupts.
   - Structured seating endpoint validation (eliminating HTTP 500 on missing `slot_pose`), unified `validate_seating_evidence` adjudication across worker/SDK/loop clients, and config-driven metrology dimension loading (`flange_outer_mm` / `opening_min_mm`, verified against the `110 × 74 mm` compact tray spec).
   - Authoritative rotation-manifest log collection (excluding pre-void backup files) and cwd-independent offline test fixtures.
3. **Stage 3 perception & observation fixes (`v7.1.4`):** Offline verification on archived multi-view captures and benchmark datasets:
   - Independent raw-edge residuals, 2-D raw edge intersection checks, and leave-third-camera-out refit verification in `slot_geom` / `camera3` without altering existing control thresholds.
   - Reference-centered, inward-bounded (`+9 px` inward, `-16 px` outward) side-wall search in `assess_seating`, evaluated without tuning per-slot thresholds across the full `dev` (276 pairs) and `blind_test` (27 placements, 162 pairs) benchmarks.
   - Fine-grained `state_counts` diagnostics on 15-frame pickup consensus rejections.
   - 3-frame median anti-spike filtering and gripper-occlusion truncation detection in the last-2mm sequence classifier, re-evaluated on all three metadata-bearing recorded release sequences.

## Public data dictionary (`data/verdicts.csv`)

Each row in [verdicts.csv](data/verdicts.csv) represents one logged cycle from the 15 automated stress-loop batches on 26 December 2026 (excluding dry-run invocations):

| Field | Meaning |
|---|---|
| `record` | Sequential ID (`S001`–`S061`) in chronological batch order |
| `batch` | De-identified batch index (`B01`–`B15`) |
| `cycle` | 1-indexed cycle number within that batch |
| `slot` | Target slot: `A1`, `A2`, `B1`, or `B2` |
| `insert_ok` | `yes` if insertion succeeded and passed verification, otherwise `no` |
| `seating_verified` | `yes` if fail-closed seating check passed, otherwise `no` |
| `return_ok` | `yes` if tray return to pickup area succeeded, otherwise `no` |
| `zero_ok` | `yes` if six-axis zero reset succeeded, otherwise `no` |
| `self_heals` | Number of bounded self-healing attempts recorded in this cycle |
| `cycle_wall_s` | End-to-end wall-clock duration in seconds for completed cycles (blank if stopped early) |
| `outcome` | Canonical outcome bucket: `completed`, `preflight_hover_reject`, `mid_reauth_abort`, `seating_unconfirmed`, `closed_loop_abort`, `return_or_zero_fail`, or `other_insert_fail` |

## Privacy and reproducibility boundary

Source code, robot bridge scripts, camera extrinsics, local hostnames, network addresses, operator identifiers, raw logs, and camera images remain outside this public research archive. Authorized reviewers can verify the private frozen packages and active logs against [sources.sha256](logs/sources.sha256). Public readers can recount every stress-loop summary table directly from [verdicts.csv](data/verdicts.csv).
