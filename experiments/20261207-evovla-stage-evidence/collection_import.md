# MVE-2 collection record → replay import contract

> Status: **implemented and exercised offline; no hardware.**
> Date: 2026-12-08. Parent: [collection_design.md](collection_design.md),
> [design_followup.md](design_followup.md). This is the concrete contract that
> `tools/mve2_import.py` and `tools/mve2_run.py` accept. It replaces the
> conceptual example in `collection_design.md` §6, which is not directly
> replayable.

## 1. Entry points

```bash
# validate only
python3 tools/mve2_import.py --self-test
python3 tools/mve2_import.py \
  --input data/mve2_constructed.jsonl \
  --out-episodes data/mve2_precollection_constructed/episodes.jsonl \
  --out-report data/mve2_precollection_constructed/import_report.json \
  --out-markdown data/mve2_precollection_constructed/import_report.md

# import + A/B/B+spatial/B+spatial+temporal + formal/constructed partition
python3 tools/mve2_run.py \
  --input data/mve2_constructed.jsonl \
  --out-dir data/mve2_precollection_constructed

# mixed denominator fixture (duplicate episode_id is expected and exits 3)
python3 tools/mve2_run.py \
  --input data/mve2_mixed_fixture.jsonl \
  --out-dir data/mve2_mixed_run
```

`mve2_run.py` is the end-to-end entry. It calls the same importer for every
record; it does not bypass validation. Duplicate `episode_id` exits 3 after
writing the audit outputs. A failed acceptance exits 2.

## 2. Input record

One JSON object per physical release. JSONL is preferred; a JSON array is also
accepted.

```json
{
  "episode_id": "mve2-...",
  "session_id": "mve2-...",
  "attempt_id": "mve2-...",
  "source": "pre_collection",
  "trial_class": "real",
  "time_source": "sensor_capture",
  "clock_domain": "utc",
  "t_release": "2026-12-08T12:00:00.000Z",
  "command_outcome": "COMPLETED",
  "views": {
    "side_depth": {
      "source": "d435i_side",
      "calibration_id": "side_ref_...",
      "clock_domain": "utc",
      "time_source": "sensor_capture",
      "frames": [
        {"t": "2026-12-08T12:00:00.100Z", "path": "...", "depth_mm": 4.45},
        {"t": "2026-12-08T12:00:00.200Z", "path": "...", "depth_mm": 4.46},
        {"t": "2026-12-08T12:00:00.300Z", "path": "...", "depth_mm": 4.46},
        {"t": "2026-12-08T12:00:00.400Z", "path": "...", "depth_mm": 4.45}
      ]
    },
    "top": {
      "source": "gemini_top",
      "calibration_id": "top_...",
      "clock_domain": "utc",
      "time_source": "sensor_capture",
      "frames": [{"t": "2026-12-08T12:00:00.400Z", "path": "..."}],
      "association": "inside_target"
    },
    "independent": {
      "source": "aux_view_or_reviewer",
      "calibration_id": "aux_...",
      "clock_domain": "utc",
      "time_source": "sensor_capture",
      "role": "ground_truth_only",
      "frames": [{"t": "2026-12-08T12:00:00.400Z", "path": "..."}]
    }
  },
  "candidate_features": {
    "bottom_mm": 4.46,
    "dy_mm": 0.0,
    "dx_mm": 0.0,
    "width_mm": 128.0,
    "bottom_sigma_mm": 0.05,
    "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
    "expected_depth_m": 0.00446,
    "tolerance_m": 0.002,
    "object_present": true,
    "target_visible": true,
    "scene_shift": false,
    "mask_fragmented": false,
    "object_target_association": "inside_target",
    "timestamp_class": "captured"
  },
  "ground_truth": {
    "label": "seated",
    "source": "independent_view_or_operator",
    "confidence": "high",
    "independence": "independent",
    "reviewer": "...",
    "reviewed_at": "...",
    "note": "..."
  }
}
```

The depth sequence may be carried per frame (`depth_mm`, `bottom_mm` or
`value_mm` inside each side frame) or as `candidate_features.bottom_values_mm`.
For a real record, prefer the per-frame form so the sequence is tied to the
captured frames. The sequence must cover every side frame, have the same length
as the frame list, and contain only finite values.

`trial_class` is `real`, `constructed` or `fixture`. The importer also infers it
from `source` when the field is absent:
`constructed` → constructed; `pre_collection`/`real`/`hardware` → real;
`fixture` → fixture.

### Cross-domain conversion

When a view's `clock_domain` differs from the release `clock_domain`, the view
must carry an explicit, traceable conversion:

```json
"time_conversion": {
  "from_domain": "side_clock",
  "to_domain": "utc",
  "offset_ms": 1000.0,
  "method": "session_log_offset",
  "evidence": "session log line 42: side clock = UTC - 1000 ms"
}
```

`t_target = t_source + offset_ms`. `offset_ms` must be finite; `method` and
`evidence` must be non-empty. No conversion → `clock_domain_mismatch`;
incomplete conversion → `time_conversion_incomplete`. The applied conversion is
recorded in `mve2.timing.time_conversions` for audit.

## 3. Candidate-visible vs evaluation-only

| Used by the candidate B/S/T | Evaluation only |
|---|---|
| `views.side_depth` (frames, depth values, calibration, clock/time source) | `views.independent` |
| `views.top` (frames, calibration, association) | `ground_truth.label` |
| `candidate_features` | `ground_truth.independence`, reviewer, note |
| `t_release`, `clock_domain`, `command_outcome` | — |

The importer builds `b_measurement` and `after_release` only from the
candidate-visible fields. `views.independent` is never read by the classifiers;
it is recorded as `independent_view_present`. `mve2_run.py` re-runs the
classifiers on a copy with `ground_truth` removed and reports
`candidate_only_check=pass` when the labels are unchanged.

## 4. Field mapping

| Collection field | Replay field |
|---|---|
| `candidate_features.bottom_mm / 1000` | `b_measurement.measured_depth_m` |
| `candidate_features.expected_depth_m` | `b_measurement.expected_depth_m` (required for real; default `0.00446` with a warning) |
| `candidate_features.tolerance_m` | `b_measurement.tolerance_m` (required for real; default `0.002` with a warning) |
| `candidate_features.bottom_mm`, `dy_mm`, `dx_mm`, `width_mm` | `b_measurement` same names |
| side frames + per-frame depth / `bottom_values_mm` | `b_measurement.frames`, `bottom_values_mm`; `window_span_ms` computed from the first/last captured timestamps |
| `bottom_sigma_mm` | `b_measurement.bottom_sigma_mm` |
| `object_present`, `target_visible`, `scene_shift`, `mask_fragmented` | `b_measurement` same names |
| `object_target_association` (or `views.top.association`) | `after_release.association` |
| `views.top` frames/calibration | `after_release` path/timestamp/source validity |
| `ground_truth.label` | `ground_truth.label` mapped; original kept as `physical_label` |
| `ground_truth.independence` | `ground_truth.independence` |
| `time_source`, `clock_domain`, `time_conversion` | `mve2.timing` / `mve2.time_sources` / `mve2.time_conversions` |
| validation result | `mve2.validation` (`status`, `reason`, `warnings`) |

Physical labels map as:

| Physical label | Replay label |
|---|---|
| `seated` | `success` |
| `rim_blocked`, `lateral_offset`, `wrong_slot`, `rebound`, `not_seated` | `failure` |
| `unknown` | `unknown` |

## 5. Capture-time and clock validation

The importer parses `t_release` and every candidate/top frame `t` as tz-aware
ISO 8601 and stores:

- `frame_span_ms` = last frame − first frame (the evidence window's own span);
- `release_to_first_ms` = first frame − release;
- `release_to_last_ms` = last frame − release;
- `within_2s` = first ≥ release and last ≤ release + 2000 ms.

Rules:

1. **Time source.** `time_source` must be `sensor_capture` (preferred) or
   `captured` for release, side and top. `derived`, `file_mtime`, `session_log`
   and missing are recorded but the temporal verdict cannot succeed:
   `release_time_source_not_captured`, `side_time_source_not_captured`,
   `top_time_source_not_captured` (or `*_missing`).
2. **Comparability.** Naive timestamps are `release_time_not_comparable` /
   `frame_timestamp_not_comparable`.
3. **Clock domains.** The release domain is the record `clock_domain`. Each
   view declares its own. A cross-domain view needs the traceable
   `time_conversion` above; otherwise `clock_domain_mismatch`.
4. **Window.** The first candidate frame must be at or after release
   (`frame_before_release`); the last must be within 2.0 s
   (`window_exceeds_2s`); the top frame is checked the same way.
5. **Missing release.** The frame span is still computed; the release-to-frame
   values are null; the reason is `release_time_missing`; B can still run, but
   the temporal group is `unknown`.

`window_span_ms` in `b_measurement` is the captured `frame_span_ms`, not the
time since release. The two quantities are reported separately.

## 6. Side-depth calibration and depth sequence

- `views.side_depth.calibration_id` is required:
  `side_depth_calibration_missing` otherwise. The top calibration is required
  when the top view exists: `top_calibration_missing`.
- The depth sequence must come from the side frames or
  `candidate_features.bottom_values_mm`:
  - neither → `depth_sequence_missing`;
  - a frame is missing a value, or the value count ≠ frame count →
    `depth_sequence_frame_mismatch`;
  - any NaN/inf → `depth_sequence_non_finite`;
  - a non-list value → `depth_sequence_invalid`.
- Any of these makes the record invalid; **the temporal group returns
  `unknown`**, never `success`. B and the spatial group may still run on the
  remaining candidate features for audit, but they are not in the formal
  denominator.

## 7. Duplicate `episode_id` and the denominators

Duplicate detection happens **before aggregation**:

- Every conflicting record is retained in `import_report.json` under
  `conflicts`, with its input index, source, physical label and reason.
- All records sharing the duplicated ID are marked `status=duplicate`,
  `reason=duplicate_episode_id`, `assessable=false` and excluded from every
  denominator.
- The entry prints an explicit error and exits **3** (after writing the audit
  outputs). The `reproduce_mve2.sh` script expects this for the mixed fixture.

Denominators:

| Bucket | Definition |
|---|---|
| Formal eligible | `trial_class=real` and `validation.status=valid` and `independence=independent` and not duplicate |
| Constructed | `trial_class=constructed` and assessable |
| Fixture | `trial_class=fixture` and assessable |
| Invalid | `status=invalid`; excluded from formal/constructed/fixture metrics |
| Duplicate | `status=duplicate`; excluded from every denominator |

Formal statistics never include a constructed or fixture record. Constructed
metrics are reported in a separate `constructed_summary.md`; the formal summary
uses only real, independent, valid trials.

The mixed fixture `data/mve2_mixed_fixture.jsonl` is a contract test, not a
physical result. It has 11 inputs: 4 valid, 5 invalid, 2 duplicate; 2 formal
eligible (1 positive, 1 negative), 1 constructed, 1 fixture. The mixed
acceptance checks those counts and that no invalid record has a temporal
`success`.

## 8. Acceptance and commands

```bash
cd experiments/20261207-evovla-stage-evidence
python3 tools/mve2_import.py --self-test
bash reproduce_mve2.sh
```

`reproduce_mve2.sh` runs:

1. the importer self-test (time source, clock conversion, calibration, depth
   sequence, duplicate, candidate-only and the earlier timing cases);
2. the three constructed acceptance cases (stable seated, missing release,
   rebound) — 3/3 PASS;
3. the mixed denominator fixture — duplicate exit 3 expected, 19/19 mixed
   acceptance checks PASS;
4. the artifact hashes.

The original three constructed cases remain in `data/mve2_constructed.jsonl`.
The mixed fixture is `data/mve2_mixed_fixture.jsonl`.

## 9. Pre-collection acceptance checklist (~10 items)

Before the first real pre-collection, verify each item:

1. **Release event.** `t_release` is captured from the release event (gripper
   open accepted and measured width crossing the threshold), tz-aware, with a
   declared clock domain and `time_source=sensor_capture`.
2. **Frame comparability.** Every candidate frame has a captured timestamp in
   the same clock domain; the first is at/after release and the last is within
   2.0 s. `frame_span_ms`, `release_to_first_ms`, `release_to_last_ms` are all
   recorded separately.
3. **Cross-domain conversion.** Any side/top view on a different clock has a
   `time_conversion` with `from_domain`, `to_domain`, finite `offset_ms`,
   `method` and `evidence`; the applied conversion is in the audit row.
4. **Views and calibration.** Side/depth and top views are calibrated and
   pinned by `calibration_id`; the independent GT view is not consumed by the
   candidate.
5. **Depth sequence.** The side depth values are per frame (preferred) or in
   `bottom_values_mm`; the count matches the frames, and there is no missing or
   non-finite value.
6. **Independent truth.** `ground_truth.label` comes from the independent view
   or a blind human review; `independence` and `reviewer` are recorded.
7. **Identity.** `episode_id`, `session_id`, `attempt_id` are unique and
   preserved; related frames are grouped under one episode.
8. **Duplicate handling.** Duplicate `episode_id` is detected before
   aggregation, all conflicting records are retained for audit, the entry
   errors with exit 3, and none enters a denominator.
9. **Offline acceptance.** `tools/mve2_import.py --self-test` and
   `bash reproduce_mve2.sh` pass; the 9 MVE-1 artifacts remain byte-identical
   to `b4fcb43`.
10. **Authorization and safety.** The real pre-collection needs a separate,
    explicit, per-session operator authorization; no motion is triggered by the
    importer, the replay or CI; the hardware workflow and stop rules apply.

## 10. Boundary

This contract is offline. It does not collect, does not move the arm and does
not validate a physical rate. The constructed and mixed fixtures exercise the
import, validation and denominator logic; the first real pre-collection still
requires the checklist above and a separately authorized session.

## 11. Pre-collection export chain

`tools/export_precollection.py` consumes `data/mve2_precollection/manifest.json`
and the recorded gateway/Orbbec/D435i artifacts, then writes:

| Output | Role |
|---|---|
| `episode_complete.jsonl` | complete record using the top device clock; expected `valid`, B/S/T success |
| `episode_missing_clock.jsonl` | side view declared on `host_epoch`, no conversion; expected `clock_domain_mismatch`, T unknown |
| `episode_side_host_read.jsonl` | recorded D435i post series with host-read time only; expected `side_time_source_not_captured`, T unknown |
| `blind_packet.json` / `.md` | independent observation packet with the same `episode_id`; no candidate features, verdicts or prior labels |
| `blind_labels_template.json` | blank label form for the blind annotator |
| `export_report.json` / `.md` | open request, gripper crossing, camera source inventory and missing fields |

Reproduce:

```bash
JCHENG_ROOT=/path/to/jcheng-robotics bash reproduce_precollection.sh
```

The complete and missing-clock records are constructed fixtures, not physical
trials. The blind packet is a template; the first real pre-collection must
replace its frames/labels. The fields still missing before that session are
listed in `result_precollection_export.md` §5 (raw open receipt time, raw
gripper series, side device time, side frame identity, top device-to-host boot
anchor, independent reviewer label, release threshold, operator authorization).

## 12. Acquisition wiring

`tools/capture_precollection.py` is the operator-side orchestrator:

| Mode | Behaviour |
|---|---|
| `plan` | prints the exact gateway/read-only/camera wiring and the missing signals; no hardware |
| `replay` | consumes the recorded manifest and writes a live-shaped capture bundle for offline acceptance |
| `live` | uses `GatewayClient` (`scope=gripper` lease, validate/execute), `PiperReadOnlyBus`/`0x2A8`, the existing `depth_capture.py`/`side_depth.py`; requires `--operator-authorized --execute` and `--side-measure-json` |

The live wiring records the `command_id`/`episode_id`, the gateway request and
acceptance times, every `0x2A8` frame with its `time.monotonic()` receipt, the
release-threshold crossing, the top frame IDs/device times/host read
times/calibration, the side raw frame IDs/host read times/calibration, and the
independent frame hashes. It does not add a second camera owner, motion path or
DDS participant.

The constructed export is **fixture-locked**: even if the manifest declares
`source=pre_collection` / `trial_class=real` / `independence=independent`, the
record stays constructed and `formal_eligible=0`. The regression is
`manifest_real_variant.json`.

`tools/merge_blind_label.py` verifies the packet/record episode IDs, every blind
frame hash, the no-candidate-data flags, and candidate/blind path/hash
disjointness before merging the blind label. A live record whose side depth is
host-read only stays invalid for the temporal verdict after the merge.

Reproduce all of it with `bash reproduce_precollection.sh`. The live command
and the actual missing signals are in `result_acquisition_wiring.md` §5–§6.
