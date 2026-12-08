# MVE-2 pre-collection export report

**Constructed offline fixture; not a physical trial.**

## Fixture lock

| Field | Value |
|---|---|
| Enabled | True |
| Requested source | constructed |
| Requested trial class | constructed |
| Requested independence | constructed |
| Forced source | constructed |
| Forced trial class | constructed |
| Forced independence | constructed |

## Evidence separation

| Evidence | Path | SHA-256 |
|---|---|---|
| Candidate image | `servo_session/runs_20261205/seated_top.png` | `sha256:dc30e9ad5d95375fd2cafb419c31a5c5f7ce7a69ab75e5c6a29df6d2ee051ac1` |
| Blind blind_side_000 | `servo_session/runs_20261205/side.png` | `sha256:50199483c2e0a976c5b01b4fe1d4332bd7da36b08c792b281639d99e0ce691a7` |
| Overlap | — | none |
| Blind flags | — | {'candidate_data_included': False, 'candidate_verdicts_included': False, 'ground_truth_included': False} |

## Open request

| Field | Value |
|---|---|
| Event | `ckw_labpick/system/deploy/piper-cell/evidence/20261206_place_bias_side_depth/gateway_run12_tail.jsonl` line 2 |
| Target | 0.0995 m |
| Outcome | COMPLETED |
| Feedback | 99.2 mm |
| Raw receipt time | None |
| Receipt clock | host_monotonic (piper_readonly.PiperChannelState.gripper_at; not exported) |
| Timestamp source | missing |

## Gripper crossing

| Field | Value |
|---|---|
| Threshold | 90.0 mm |
| Last below | 89.8 mm at t=0.1 s |
| First crossing | 90.4 mm at t=0.15 s |
| Crossing interval | 50.0 ms |
| Clock | host_monotonic |
| Timestamp source | constructed |

## Camera source inventory

| Source | Device time | Host read time | Calibration | Frame IDs | Per-frame depth | Conversion evidence | Importer expectation |
|---|---|---|---|---|---|---|---|
| Top (Orbbec) | `depth_us` / `colour_us` | `host_us` | `calib_cell_to_top_20261130` | `frame_000..frame_003` | constructed seated reference | device and host times recorded; release uses the device clock; host read times are evidence only | valid |
| Side (D435i) | **none** | file mtime only | `side_ref_20261205` | none written | recorded P03 post series | **none** | `side_time_source_not_captured` |
| Independent | derived | file mtime | side_ref_20261205 | blind packet IDs | not consumed | blind packet only | not a candidate input |

## Records

| Record | Expected status | Expected reason | Expected temporal |
|---|---|---|---|
| `episode_complete.jsonl` | valid | — | success |
| `episode_missing_clock.jsonl` | invalid | `clock_domain_mismatch` | unknown |
| `episode_side_host_read.jsonl` | invalid | `side_time_source_not_captured` | unknown |

## Still missing for the first real pre-collection

- open_request.raw_receipt_time — the gateway GRIPPER event has no receipt timestamp
- gripper_series.raw_receipt_times — only the closed/open endpoints are recorded; intermediate times are constructed
- side_capture.device_time — the D435i v4l2-ctl path writes raw frames only
- side_capture.per_frame_timestamp — the recorded P03 series has values but no frame timestamps or frame IDs
- top_capture.device_to_host_conversion — host read times are recorded, but no boot-time anchor maps the device clock to host epoch
- independent.reviewer_label — the blind packet is a blank template; no independent human label yet
- release_threshold — 90 mm is assumed; the real session must pin it from the gripper/tray geometry
- operator_authorization — the real pre-collection needs a separate per-session authorization
