# Four-slot fixed-policy results and same-day engineering revisions

**Across 120 fixed-policy attempts (`l1.0-staged-reauth-v2`, 30 per slot), 112 passed algorithmic verification, 114 of 115 physical descents were field-verified as seated, and zero algorithmic false positives occurred.** Including the two externally voided camera-interference aborts gives 112 passes in 122 total attempts (A1: 30/32).

## 1. Fixed-policy 120-attempt recount (`l1.0-staged-reauth-v2`)

Every row in [verdicts.csv](data/verdicts.csv) with `in_fixed_120=yes` maps to one cell below.

| Slot | Pipeline | Full pass | Continue pass | Algorithmic pass | Motion complete | Field seated (`field_label=seated`) | Algorithmic FP |
|---|---|---:|---:|---:|---:|---:|---:|
| A1 | `staged_reauth_v2` | 29/29 | 1/1 | 30/30 (100.0%) | 30/30 | 30/30 | 0 |
| A2 | `staged_reauth_v2` | 28/29 | 1/1 | 29/30 (96.7%) | 29/30 | 29/29 | 0 |
| B1 | `staged_reauth_v2` | 22/27 | 2/3 | 24/30 (80.0%) | 25/30 | 26/26 | 0 |
| **Subtotal (A1–B1)** | **`staged_reauth_v2`** | **79/85** | **4/5** | **83/90 (92.2%)** | **84/90** | **85/85** | **0** |
| B2 | `legacy_single_correction` | 29/30 | 0/0 | 29/30 (96.7%) | 30/30 | 29/30 | 0 |
| **All four slots** | **Combined (120)** | **108/115** | **4/5** | **112/120 (93.3%)** | **114/120** | **114/115** | **0** |

Notes on exact counts:
- **Longest consecutive pass streak:** 55 consecutive attempts (`R056`–`R110`).
- **Two-sided Clopper-Pearson 95% lower bounds (protocol denominator):** A1 `88.43%`, A2 `82.78%`, B1 `61.43%`, B2 `82.78%`, combined four-slot `87.29%`.
- **All-inclusive denominator (including `V01`–`V02`):** A1 `30/32` (`93.8%`), staged subtotal `83/92` (`90.2%`), overall `112/122` (`91.8%`). Both voided rows aborted before descent when an external process disrupted the third-camera daemon.

## 2. Error-budget summary (private log aggregation)

Against the nominal `±0.265 mm` short-axis (`x`) and `±0.615 mm` long-axis (`y`) slot clearances:

- **High-hover convergence (`z ≈ 81 mm`, A1/A2/B1):** Closed-loop visual alignment reduced median radial center error from `2.135 mm` (A1), `1.072 mm` (A2) and `2.773 mm` (B1) down to `0.065 mm`, `0.106 mm` and `0.138 mm`, with median post-correction yaw error `0.033°–0.043°`.
- **Mid-descent drift (`z = 81 → 51 mm`, after static per-slot compensation):** Measured residual drift at `z = 51 mm` reached mean `dx = -0.363 ± 0.133 mm` (peak `|r| = 0.708 mm`, ~2.7× the `±0.265 mm` short-axis margin) on A2 (`n = 29`) and `dx = -0.192 ± 0.057 mm`, `dy = +0.175 ± 0.103 mm` (peak `|r| = 0.504 mm`) on A1 (`n = 30`). Re-authorizing and replanning at `z = 51 mm` absorbed this drift before rim contact, enabling 85/85 physical seatings across A1–B1.

## 3. Audit of all eight non-passing protocol rows and two voided rows

| Records | Slot | Mode | Physical result | Root cause |
|---|---|---|---|---|
| `R028`, `R037`, `R054`, `R116` | B1 (3), A2 (1) | Full | No descent (safe abort) | Residual hover correction `< 0.10°` fell inside the actuator deadband; aborted after 3 cycles |
| `R055` | B1 | Continue | No descent (safe reject) | Target-field mismatch check rejected continuation command |
| `R111` | B1 | Full | Seated (`field_label=seated`) | Bottom settle timeout: final joint static error `0.101°` exceeded `0.100°` / 3 s gate by `0.001°` |
| `R046` | B1 | Full | Seated (`field_label=seated`) | Conservative false negative: side-view short-axis residual (`-2.58 mm`) exceeded `-1.85 mm` threshold |
| `R120` | B2 | Full | **Rim contact (`not_seated`)** | Legacy single-correction path descended without mid-descent re-auth; caught as true negative (`seating_verified=no`) |
| `V01`, `V02` (`in_fixed_120=no`) | A1 | Full (1), Continue (1) | No descent (safe abort) | External disruption of the third-camera daemon prevented frame readiness |

## 4. Same-day engineering revisions (`v3`–`v4.4.2`) and automated stress loops

Following the 120-attempt root-cause audit, eight frozen engineering snapshots (`v3` through `v4.4.2`, digests in [sources.sha256](logs/sources.sha256)) were produced on 25 December between 15:18 and 21:04:

1. **`v3` (deadband & kinematics gate):** Added bounded back-off before small `correct` steps (`0.015°–0.25°`) to escape servo stiction, added settled tolerances (`0.14°` for `correct`, `0.18°` for `place`), and replaced a brittle open-loop simulation slip check with kinematic pre-validation. Early smoke logs: `3/6` (`v3`) and `2/4` (`v3.1`) before reverting B2 temporarily in `v3.2` (`1/1`).
2. **`v4` & `v4.1` (unified four-slot pipeline & wider pickup):** Migrated B2 onto the unified `slot_geom` + `z = 51 mm` mid-descent re-authorization path (`8/8` across all four slots, all field-verified seated), and widened pickup detection to support `0°` transverse and steep-angle tray poses while preserving long-axis alias rejection.
3. **`v4.2` & `v4.2-safe-descend` (cycle-time reduction):** Introduced 20 Hz streaming paths and early gripper confirmation (`7/8`; one B1 oblique-pickup failure due to loose `1.0°` approach tolerance led to tightening approach tolerance to `0.25°` and restoring `15°/s` pickup descent).
4. **`v4.3` (resident vision & evening-lighting fallback):** Moved vision inference into a resident local worker with SSH multiplexing and added a cliff-edge fallback for flat evening lighting (`5/7`; two B1 mid-descent failures occurred before adding the fallback, followed by `5/5` across all four slots).
5. **`v4.4`, `v4.4.1` & `v4.4.2` (Tier-2 acceleration & two-stage retreat):** Added C² trapezoidal S-curve profiles for unloaded transit, cached mirror rendering (1633.9 ms → 30.3 ms), tightened `carry` settle timing for camera pipeline latency (`v4.4.1`), and split post-release withdrawal into a `15°/s` vertical clear stage (`45 mm`) followed by a `48°/s` upper retreat (`v4.4.2`) after one A1 run (`R43` of the post-v2 log) nudged the tray during a fast bottom retreat and was caught by the seating check. Across the combined `v4.4`/`v4.4.1`/`v4.4.2` development log: `20/27` passed (`25` full, `2` continue).

**Post-v2 run ledger summary (`runs.jsonl`, 51 multi-revision rows):** `41/51` algorithmic passes (`43/51` motion complete, `15/15` inspected runs field-verified seated, `36` pending manual label, `0` false positives).

**Automated end-to-end stress loop (11 batches, 21 attempted cycles through 21:54):**
- `10/21` (`47.6%`) completed full pick → place → seating-check → random return → zero cycles.
- `10/12` (`83.3%`) of cycles that actually dispatched placement motion passed (`1` mid-descent re-auth abort on B2; `1` `v4.4.1` fast-retreat seating unconfirmed on A1 prior to `v4.4.2`).
- `9/21` cycles were blocked at preflight hover preview before issuing any robot motion (0 collisions), concentrated when the preceding automated return placed the tray at yaw `99.1°–103.6°` and triggered the grid-alias / dual-view completeness guard.

## 5. Limits of the evidence

- **Fixed-policy scope:** Only `l1.0-staged-reauth-v2` completed a fixed-policy 30-attempt-per-slot evaluation, and B2 in that study still ran the legacy single-correction pipeline.
- **Unverified final revision at scale:** Revisions `v3`–`v4.4.2` changed control, perception and timing across small batches; their combined `41/51` ledger and `10/21` stress-loop record cannot be reported as a fixed-policy reliability rate for `v4.4.2`.
- **Open pickup-angle bottleneck:** Automated loop testing exposed recurring preflight grid-alias rejections around `99°–104°` return yaw that must be resolved before running a fixed-policy Tier-2/Tier-3 study on `v4.4.2+`.
- **Public audit boundary:** On-site physical labels come from private session records; public readers can verify arithmetic consistency from [verdicts.csv](data/verdicts.csv) but cannot independently re-score physical seating from raw images.
