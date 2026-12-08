# PiPER first pre-collection export chain — offline acceptance

> Status: **export/import/replay path working offline; 3/3 acceptance checks
> pass; no physical data.** Date: 2026-12-08. Base: `e89c8ea` (MVE-2 import
> contract). The MVE-1 frozen data and v1/v2 results are unchanged. No robot,
> camera, DDS, serial or motion.

## 1. What was built

| Artefact | Role |
|---|---|
| `tools/export_precollection.py` | reads the pre-collection manifest, the gateway GRIPPER event, the Orbbec capture meta, the D435i side post series and the reference frames; writes the MVE-2 records, the blind packet and the export report |
| `data/mve2_precollection/manifest.json` | the constructed attempt: recorded endpoints, source paths, threshold, calibration IDs and constructed intermediate values |
| `data/mve2_precollection/export/episode_complete.jsonl` | complete record (top device clock, valid) |
| `data/mve2_precollection/export/episode_missing_clock.jsonl` | side view declared on `host_epoch`, no conversion |
| `data/mve2_precollection/export/episode_side_host_read.jsonl` | recorded D435i post series with host-read time only |
| `data/mve2_precollection/export/blind_packet.json` / `.md` | independent observation packet for the blind annotator |
| `data/mve2_precollection/export/blind_labels_template.json` | blank label form |
| `data/mve2_precollection/export/export_report.json` / `.md` | open request, crossing, camera source inventory, missing fields |
| `reproduce_precollection.sh` | one-command export + three-record acceptance |

The complete and missing-clock records are **constructed fixtures**, not
physical trials. The blind packet is a template; it contains no candidate
features, no candidate verdicts and no prior labels.

## 2. Open request and gripper crossing

The recorded gateway event:

| Field | Value |
|---|---|
| Event | `ckw_labpick/.../gateway_run12_tail.jsonl` line 2 |
| Kind / target | `GRIPPER` / 0.0995 m |
| Outcome | `COMPLETED` |
| Feedback | 99.2 mm |
| Raw receipt time | **missing** |
| Receipt clock | `host_monotonic` (`piper_readonly.PiperChannelState.gripper_at`; not exported) |

The read-only `0x2A8` feedback uses `time.monotonic()` for `gripper_at`, but the
gateway event log records only the final feedback value. The export therefore
keeps the recorded endpoints (closed 55.9 mm, open 99.2 mm) and constructs the
intermediate series:

| Frame | Opening | Time (constructed monotonic) |
|---|---:|---:|
| last below threshold | 89.8 mm | 0.100 s |
| first crossing | 90.4 mm | 0.150 s |
| crossing interval | — | **50.0 ms** |

The threshold is 90 mm, marked **assumed** (owner 2026-12-06 open-rad 91 mm);
the real session must pin it. The crossing interval is preserved; the absolute
alignment to the top device clock is constructed.

## 3. Camera source inventory

| Source | Device time | Host read time | Calibration | Frame IDs | Per-frame depth | Conversion evidence |
|---|---|---|---|---|---|---|
| Top (Orbbec Gemini 335L) | `depth_us` / `colour_us` | `host_us` | `calib_cell_to_top_20261130` | `frame_000..frame_003` | constructed seated reference `[4.45, 4.46, 4.46, 4.45]` | device and host times recorded; the release uses the device clock; host read times are evidence only |
| Side (D435i v4l2-ctl) | **none** | file mtime only | `side_ref_20261205` | none written | recorded P03 post series `[4.37, 4.40, 4.36, 4.37]` | **none** |
| Independent | derived | file mtime | top / side references | blind packet IDs | not consumed | blind packet only |

The top meta is `capture_meta_1201.json` (10 frames; device `depth_us`/
`colour_us`, host `host_us`, serial `CP2C8630023G`). The first four frames span
133.492 ms in the device clock; release-to-first 284.598 ms; release-to-last
418.090 ms. The complete record uses the **device clock** as the release clock.
The host read times are kept in the export report; there is no boot-time anchor
that maps the device clock to host epoch, so no device-to-host epoch conversion
is claimed.

The side path writes `depth_*.raw` via `v4l2-ctl` and no timestamps. Its
recorded post series is a failure (A-20261201-P03, dy −7 mm); the record is a
source-inventory fixture, not a formal trial.

## 4. Offline acceptance

Each record was run through the same `tools/mve2_run.py` entry.

| Record | Status | Reason | B | B+spatial | B+spatial+temporal |
|---|---|---|---|---|---|
| `episode_complete.jsonl` | **valid** | — | success | success | **success** |
| `episode_missing_clock.jsonl` | **invalid** | `clock_domain_mismatch` | success | success | **unknown** |
| `episode_side_host_read.jsonl` | **invalid** | `side_time_source_not_captured` | success | failure (`post_release_outside_target`) | **unknown** |

The complete record: frame span 133.492 ms, release-to-first 284.598 ms,
release-to-last 418.090 ms, 4/4 depth values, all time sources `sensor_capture`.
The missing-clock record keeps the same timing but declares the side view on
`host_epoch` with no conversion; the temporal group returns `unknown`. The side
host-read record keeps the recorded P03 values but only a host-read timestamp;
the temporal group returns `unknown`.

The blind packet has the **same episode_id** as the complete record
(`piper-precol-001`), with `candidate_data_included=false`,
`candidate_verdicts_included=false`, `ground_truth_included=false`, and a blank
`blind_labels_template.json`.

## 5. Still missing for the first real pre-collection

1. **Raw open-request receipt time.** The gateway event has no timestamp; the
   `gripper_at` monotonic receipt is not exported. The first session must record
   the open-accepted receipt time with its clock.
2. **Raw gripper feedback series.** Only the closed/open endpoints are recorded;
   the last-below/first-crossing frames and their receipt times must be captured
   from `0x2A8` at a known rate.
3. **Side-depth device time.** The D435i `v4l2-ctl` path writes raw frames only;
   no device or host timestamp is written. The first session must record the
   sensor timestamp (or a traceable conversion).
4. **Side per-frame value/frame identity.** The P03 series has values but no
   per-frame timestamps or frame IDs; the first session must tie each depth
   value to its frame.
5. **Top device-to-host boot anchor.** The host read times are recorded, but no
   boot-time anchor maps `depth_us` to host epoch. The first session must record
   the anchor if the release clock is host epoch.
6. **Independent reviewer label.** The blind packet is a blank template; no
   independent human label exists. The first session needs a reviewer and a
   completed blind label.
7. **Release threshold.** 90 mm is assumed; pin it from the gripper/tray
   geometry.
8. **Operator authorization.** The real pre-collection needs a separate,
   explicit, per-session authorization.

## 6. Commands run

```bash
cd experiments/20261207-evovla-stage-evidence
JCHENG_ROOT=/path/to/jcheng-robotics bash reproduce_precollection.sh
# equivalent:
python3 tools/export_precollection.py \
  --root /path/to/jcheng-robotics \
  --manifest data/mve2_precollection/manifest.json \
  --out-dir data/mve2_precollection/export
for name in complete missing_clock side_host_read; do
  python3 tools/mve2_run.py \
    --input data/mve2_precollection/export/episode_${name}.jsonl \
    --out-dir data/mve2_precollection/run_${name}
done
```

The acceptance script prints:

```text
PASS complete=valid/T-success; missing-clock=clock_domain_mismatch/T-unknown;
side-host-read=side_time_source_not_captured/T-unknown;
blind packet=no candidate data/blank labels
```

## 7. Artefact hashes

| Artefact | SHA-256 |
|---|---|
| `manifest.json` | `12ee183b…` |
| `capture_meta_1201.json` | `04f46fcc…` |
| `episode_complete.jsonl` | `cb573af3…` |
| `episode_missing_clock.jsonl` | `e96fca53…` |
| `episode_side_host_read.jsonl` | `6e570056…` |
| `blind_packet.json` | `9872d2c9…` |
| `blind_labels_template.json` | `e2b806d8…` |
| `export_report.json` | `7697e028…` |
| `run_complete/import_report.json` | `e50fcc45…` |
| `run_missing_clock/import_report.json` | `e9dc8148…` |
| `run_side_host_read/import_report.json` | `3bce948a…` |

## 8. Verdict

The export → import → B/S/T replay path works offline on one complete
constructed record, one missing-clock record and one side host-read record. The
complete record is valid with B/S/T success; both invalid records are preserved
with their specific reasons and temporal `unknown`. The blind packet is ready
as a template but has no real annotator label. The first real pre-collection has
**not** run; it is gated on the eight fields above and a separate operator
authorization. No physical success rate or promotion decision is claimed.
