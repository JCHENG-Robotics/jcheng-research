# TrayBench 2026-12-26 results, root-cause fixes and limitations

**On 26 December 2026, TrayBench logged 47/61 completed automated pick-place-verify-return-zero cycles across 15 multi-revision development batches (peaking at 26/27 in batch `B13`), followed by Stage 1–3 engineering and vision fixes (`v7.1.4`) verified across 147/147 passing offline tests and full `dev` (48/48 TP, 0/228 FP) + `blind_test` (24/24 TP, 0/138 FP) seating benchmarks.**

## 1. Automated stress-loop recount (2026-12-26, multi-revision `v5.0`–`v7.1.3`)

Every row in [verdicts.csv](data/verdicts.csv) maps to one cell below.

### Outcome breakdown (61 logged cycles across 15 batches)

| Outcome bucket | Count | Share | Notes |
|---|---:|---:|---|
| `completed` | 47 | 77.0% | Full pick → insert → seating verify → return → six-axis zero passed |
| `preflight_hover_reject` | 6 | 9.8% | Blocked before motion dispatch (0 collisions); 4/5 recent cases at pickup yaw `94.4°–108.7°` |
| `mid_reauth_abort` | 3 | 4.9% | Safe abort at `z = 51 mm` mid-descent re-authorization (no release) |
| `seating_unconfirmed` | 1 | 1.6% | Post-release seating check refused confirmation |
| `other_insert_fail` | 4 | 6.6% | Other insertion or hover aborts before return |
| **Total logged** | **61** | **100.0%** | **Notable batches:** `B12` `9/9` (median `57.77 s`), `B13` `26/27` (median `56.36 s`) |

### Per-slot breakdown

| Slot | Logged cycles | Completed | Preflight hover reject | Other non-completed |
|---|---:|---:|---:|---:|
| A1 | 16 | 13 | 1 | 2 |
| A2 | 13 | 11 | 1 | 1 |
| B1 | 16 | 11 | 2 | 3 |
| B2 | 16 | 12 | 2 | 2 |
| **Total** | **61** | **47** | **6** | **8** |

Note: Batch `B12` additionally had an unlogged 10th cycle (A2 hover abort followed by continuation recovery) prior to the Stage 1 terminal-row logging fix; all counts above reflect strictly the 61 rows present in the archived stress-loop JSONLs.

## 2. Stage 1–2 engineering fixes verified (`v7.1.4`)

| Area | Defect identified in audit | Fix implemented & verified |
|---|---|---|
| Fault-code parsing | Python truthiness treated normal `"0000"` as fault, mislabeling 27 L3 records as `CAN_OR_LIMIT_FAULT` / `motion_prohibited=True`; stress loop ignored L3 blocks | Added unified `parse_fault_code` / `is_hardware_fault_code`; normal `"0000"` / `0` no longer false-alarms, while injected non-zero faults or `motion_prohibited=True` guarantee 0 return calls |
| Continuation lineage | Continuation fallback read the latest full record by slot only, accepting unrelated same-slot pickup waypoints; exceptions dropped terminal stress-loop rows | Added `cycle_id`, `attempt_id`, `parent_attempt_id`; removed slot-only fallback (strict `parent_attempt_id` + `target` + `cycle_id` match required); wrapped every loop cycle in exception-safe terminal JSONL writer |
| Seating API & SDK | Target-only `/seating` requests raised HTTP 500 (`KeyError: slot_pose`); SDK required top-level `confirmed` missing from raw worker payloads and returned `motion_complete=True` on static checks | Worker validates `slot_pose` with structured JSON refusal (no 500) and normalizes output through `validate_seating_evidence`; SDK `seat_verify` reuses `validate_seating_evidence` with `motion_complete=False`; `prepare` blocks occupied slots / missing trays |
| Config propagation | SDK read non-existent keys (`flange_mm` / `inner_length_mm`) instead of `flange_outer_mm` / `opening_min_mm`; `slot_geom` reprojected global `CORNERS` instead of `tray_spec` corners | Fixed key resolution with `station_config_path` support and `slot_geom` corner usage; verified `110 × 74 mm` compact tray propagates end-to-end into joint margin (`mx=0.600 mm`, `my=0.800 mm`) |
| Log accounting & test isolation | `analyze_j6_and_drift.py` globbed pre-void backup files; tests broke outside `simulation/` cwd or when live `:8754` worker was running | Manifest-based deduplicated log loading, `__file__`-relative paths in `trial.py`, frozen fixture records, and `tests/conftest.py` isolation |

## 3. Stage 3 perception & observation fixes verified (`v7.1.4`)

### 3.1 Independent cross-camera verification (`slot_geom` / `camera3`)

Previously, `slot_geom` returned model-reprojected corners as `obs`, causing downstream stereo triangulation to self-validate at `0.000 px`. `camera3.analyze(..., use_geom=True)` now labels `stereo_source="model_reprojection"` and adds `independent_check` computing raw edge residuals, 2-D top-edge intersection error, and a **leave-third-camera-out** refit (top + side edges only, projected onto the held-out third-camera edge):

| Slot & height | Raw edge max (px) | Leave-third-out median / max (px) | Leave-third-out Δ(x, y, z) (mm) | Top C0 2-D intersection (px) |
|---|---:|---:|---|---:|
| A1 hover (`81 mm`) | 1.275 | 4.514 / 5.111 | `[-0.839, +0.748, -0.988]` | — (top rim) |
| A1 mid (`51 mm`) | 0.848 | 3.576 / 3.915 | `[-0.147, +0.285, -0.658]` | — (top rim) |
| A2 hover (`81 mm`) | 1.082 | 5.102 / 8.538 | `[+0.024, +0.828, -1.108]` | 0.609 |
| A2 mid (`51 mm`) | 0.870 | 4.935 / 7.012 | `[+0.044, +0.798, -1.153]` | 0.607 |
| B1 hover (`81 mm`) | 0.434 | 0.922 / 1.104 | `[-0.051, +0.010, -0.111]` | — (top rim) |
| B1 mid (`51 mm`) | 1.754 | 1.379 / 4.467 | `[-0.285, +0.108, -0.256]` | — (top rim) |
| B2 hover (`81 mm`) | 1.052 | 5.979 / 9.077 | `[+0.080, +0.534, -1.508]` | 0.760 |
| **B2 mid (`51 mm`)** | **1.290** | **8.601 / 9.950** | **`[+0.082, +1.020, -2.506]`** | **1.143** |

This independent metric directly surfaces the cross-camera Z-axis discrepancy on `B2 mid` (`8.60 px`, `Δz = -2.506 mm`), consistent with the previously observed `+0.481 mm` `notch_x − stereo_x` offset at `z = 51 mm`. Motion compensation tables were kept frozen pending physical gauge/re-calibration verification.

### 3.2 A2 side-view short-axis false-reject root cause & fix

Pixel-level inspection showed that `assess_seating` correctly measured A2's slot-frame reprojection offset (`side_slot_ref_offset_mm ≈ +2.75 mm`, `ref_px ≈ -7.0 px`), but centered the tray outer-wall search window on unshifted `lx_nom`, extending `+26 px` inward into the tray interior and locking onto an interior rib (`+3.7 px`) instead of the true outer wall (`-8.3 px`). Centering the left/right wall search windows on `lx_nom + ref_px` / `rx_nom + ref_px` with bounded inward reach (`9 px` inward, `16 px` outward) produced:

| Benchmark split | Before fix (TP / FP) | After fix (TP / FP) | Detail |
|---|---|---|---|
| `dev` (276 pairs) | 48/48 TP · 0/228 FP | **48/48 TP · 0/228 FP** | Zero regression on all slots & LT05 legacy profile |
| `blind_test` (27 groups, 162 pairs) | 19/24 TP · 0/138 FP | **24/24 TP · 0/138 FP** | A2 positive group recovered from 1/6 (`-1.74` to `-2.53 mm`) to **6/6** (`-1.14` to `+0.73 mm`); 23 negative groups remain 0 FP |

### 3.3 Pickup diagnostics & last-2mm sequence re-analysis

- **Pickup `0/15` / `4/15` diagnostics:** `pickup08.consensus`, `rotation27e`, and `vision_worker` now emit per-state failure histograms (`state_counts`) and `side_grid_gap_median_mm` in consensus outputs and abort logs.
- **Last-2mm recorded sequences (3,385 pairs across 3 metadata-bearing recordings):** Adding 3-frame median anti-spike filtering and gripper-occlusion truncation detection clarified all three sequences:
  - `a2-run1-20261224T1609`: **`normal_gravity_drop`** (`filtered_step = 0.33 mm`, `post_seat_drift = 0.01 mm`; previous `1.56 mm` step occurred during final 2 mm descent parallax while gripper remained overhead).
  - `b2-run1-20261224T1629`: **`incomplete_capture_gripper_in_frame`** (`z_end = -1.01 mm`, `top_frac = 0.41`; the 180 s capture terminated ~1 s after seating before gripper retreat, not a rim perch).
  - `a2-run2-20261224T1620`: **`release_kick_detected`** (`filtered_step = 1.24 mm`, `raw_step = 2.74 mm`, `post_seat_drift = 1.235 mm`; filtering removed the isolated 1-frame `2.74 mm` glitch at `t = 113.5 s` 55 s post-seating, while honestly retaining a sustained `~1.24 mm` post-seat-to-retreat shift for synchronized gripper-release verification).

### 3.4 Offline regression baseline

Full offline test suite (`pytest tests/test_*.py`): **147 / 147 passed** (both from repository root and `simulation/`), including 12 new Stage 1–3 regression tests.

## 4. Limits of the evidence

- **No fixed-policy hardware run on `v7.1.4` yet:** All 2026-12-26 hardware cycles (`47/61`) occurred on `v5.0`–`v7.1.3` prior to the `v7.1.4` fixes; a new fixed-policy single-arm four-slot regression is required before claiming updated hardware reliability rates.
- **Blind benchmark sample size:** While `blind_test` now achieves 24/24 TP and 0/138 FP across 27 groups, the physical negative sample count (23 groups) remains below large-sample certification thresholds.
- **Open physical items:** The `B2 mid` leave-third-out Z discrepancy (`-2.506 mm`) and the sustained `1.24 mm` shift observed in `a2-run2-20261224T1620` require synchronized hardware/calibration inspection rather than offline heuristic tuning.
