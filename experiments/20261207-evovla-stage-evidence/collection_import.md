# MVE-2 collection record → replay import contract

> Status: **implemented and exercised on three constructed records; no hardware.**
> Date: 2026-12-07. Parent: [collection_design.md](collection_design.md),
> [design_followup.md](design_followup.md). This file is the concrete contract
> that `tools/mve2_import.py` and `tools/mve2_run.py` accept. It replaces the
> conceptual example in `collection_design.md` §6, which is not directly
> replayable.

## 1. Entry points

```bash
# validate only
python3 tools/mve2_import.py --self-test
python3 tools/mve2_import.py \
  --input data/mve2_constructed.jsonl \
  --out-episodes data/mve2_run/episodes.jsonl \
  --out-report data/mve2_run/import_report.json \
  --out-markdown data/mve2_run/import_report.md

# import + A/B/B+spatial/B+spatial+temporal replay + acceptance
python3 tools/mve2_run.py \
  --input data/mve2_constructed.jsonl \
  --out-dir data/mve2_run
```

`mve2_run.py` is the end-to-end entry. It calls the same importer for every
record; it does not bypass validation.

## 2. Input record

One JSON object per physical release. JSONL is preferred; a JSON array is also
accepted. The fields below are the minimum for a valid record.

```json
{
  "episode_id": "mve2-...",
  "session_id": "mve2-...",
  "attempt_id": "mve2-...",
  "source": "pre_collection",
  "clock_domain": "utc",
  "t_release": "2026-12-07T12:00:00.000Z",
  "command_outcome": "COMPLETED",
  "views": {
    "side_depth": {
      "source": "d435i_side",
      "calibration_id": "side_ref_...",
      "clock_domain": "utc",
      "frames": [
        {"t": "2026-12-07T12:00:00.100Z", "path": "..."},
        {"t": "2026-12-07T12:00:00.200Z", "path": "..."},
        {"t": "2026-12-07T12:00:00.300Z", "path": "..."},
        {"t": "2026-12-07T12:00:00.400Z", "path": "..."}
      ]
    },
    "top": {
      "source": "gemini_top",
      "calibration_id": "top_...",
      "clock_domain": "utc",
      "frames": [{"t": "2026-12-07T12:00:00.400Z", "path": "..."}],
      "association": "inside_target"
    },
    "independent": {
      "source": "aux_view_or_reviewer",
      "calibration_id": "aux_...",
      "clock_domain": "utc",
      "role": "ground_truth_only",
      "frames": [{"t": "2026-12-07T12:00:00.400Z", "path": "..."}]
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

### Candidate-visible vs evaluation-only

| Used by the candidate B/S/T | Evaluation only |
|---|---|
| `views.side_depth` (frames, calibration, source) | `views.independent` |
| `views.top` (frames, calibration, association) | `ground_truth.label` |
| `candidate_features` | `ground_truth.independence`, reviewer, note |
| `t_release`, `clock_domain`, `command_outcome` | — |

The importer builds `b_measurement` and `after_release` only from the
candidate-visible fields. `views.independent` is never read by the classifiers;
it is recorded as `independent_view_present`. `mve2_run.py` re-runs the
classifiers on a copy with `ground_truth` removed and reports
`candidate_only_check=pass` when the labels are unchanged.

## 3. Field mapping

| Collection field | Replay field |
|---|---|
| `candidate_features.bottom_mm / 1000` | `b_measurement.measured_depth_m` |
| `candidate_features.expected_depth_m` | `b_measurement.expected_depth_m` (default `0.00446` with a warning) |
| `candidate_features.tolerance_m` | `b_measurement.tolerance_m` (default `0.002` with a warning) |
| `candidate_features.bottom_mm`, `dy_mm`, `dx_mm`, `width_mm` | `b_measurement` same names |
| `views.side_depth.frames` | `b_measurement.frames`; `window_span_ms` computed from the first/last captured timestamps |
| `candidate_features.bottom_values_mm`, `bottom_sigma_mm` | `b_measurement` same names |
| `object_present`, `target_visible`, `scene_shift`, `mask_fragmented` | `b_measurement` same names |
| `object_target_association` (or `views.top.association`) | `after_release.association` |
| `views.top` frames/calibration | `after_release` path/timestamp/source validity |
| `ground_truth.label` | `ground_truth.label` mapped; original kept as `physical_label` |
| `ground_truth.independence` | `ground_truth.independence` |
| computed timing | `mve2.timing` (also used by the temporal precondition) |
| validation result | `mve2.validation` (`status`, `reason`, `warnings`) |

Physical labels map as:

| Physical label | Replay label |
|---|---|
| `seated` | `success` |
| `rim_blocked`, `lateral_offset`, `wrong_slot`, `rebound`, `not_seated` | `failure` |
| `unknown` | `unknown` |

## 4. Timing contract

The importer parses `t_release` and every candidate frame `t` (and top frame
`t`) as tz-aware ISO 8601. It computes and stores **separately**:

- `frame_span_ms` = last frame − first frame (the evidence window's own span);
- `release_to_first_ms` = first frame − release;
- `release_to_last_ms` = last frame − release;
- `within_2s` = first ≥ release and last ≤ release + 2000 ms.

Rules:

1. The release and frame timestamps must be comparable. Naive timestamps are
   `release_time_not_comparable` / `frame_timestamp_not_comparable`.
2. Declared clock domains must agree. Different domains are
   `clock_domain_mismatch`; an undeclared domain is allowed if the timestamps
   are tz-aware, but it is a pre-collection checklist item.
3. The first candidate frame must be at or after release
   (`frame_before_release`).
4. The last candidate frame must be within 2.0 s of release
   (`window_exceeds_2s`).
5. The first/last top frame is checked the same way
   (`top_frame_before_release`, `top_window_exceeds_2s`).
6. A missing release does **not** drop the record. The frame span is still
   computed; `release_to_first_ms`/`release_to_last_ms` are null; the reason is
   `release_time_missing`; B can still run on the measurement, while the
   temporal group returns `unknown` with that reason.

`window_span_ms` in `b_measurement` is the captured `frame_span_ms`, not the
time since release. The replay's latency and the temporal window are reported
as different quantities.

## 5. Invalid reasons

The importer returns one audit row per input. The first reason is the
`reason`; secondary candidate issues are kept in `warnings`.

| Reason | Meaning | Assessable? |
|---|---|---|
| `episode_id_missing`, `session_id_missing` | identity missing | no |
| `ground_truth_missing` | no physical label | no |
| `candidate_feature_missing:<field>` | required candidate feature absent | yes; B/S/T may be unknown |
| `candidate_feature_invalid:<field>`, `candidate_feature_non_finite:<field>` | malformed candidate feature | yes; B/S/T may be unknown |
| `release_time_missing` | no release timestamp | yes; temporal unknown |
| `release_time_invalid`, `release_time_not_comparable` | unparseable/naive release | yes; temporal unknown |
| `frame_timestamp_missing`, `frame_timestamp_invalid`, `frame_timestamp_not_comparable` | frame time absent/bad | yes; temporal unknown |
| `clock_domain_mismatch` | views declare different clocks | yes; temporal unknown |
| `frame_before_release` | first frame earlier than release | yes; temporal unknown |
| `window_exceeds_2s` | last frame later than release + 2 s | yes; temporal unknown |
| `frame_span_negative` | frame order is invalid | yes; temporal unknown |
| `top_frame_before_release`, `top_window_exceeds_2s` | top view outside the window | yes; temporal unknown |

Every input is counted in the import summary; no input silently becomes zero
records.

## 6. Constructed acceptance

`data/mve2_constructed.jsonl` contains three records. `tools/mve2_run.py`
checks them end to end:

| Case | Input | Expected |
|---|---|---|
| `mve2-constructed-stable-seated` | stable seated, 4 frames, 100–400 ms after release | B, B+spatial, B+spatial+temporal all `success` |
| `mve2-constructed-missing-release` | same measurement, `t_release = null` | validation `invalid`/`release_time_missing`; B and spatial `success`; temporal `unknown`/`release_time_missing` |
| `mve2-constructed-rebound` | first frames seated, last frames above the seated bound | B and spatial `success`; temporal `failure`/`rebound_in_window` |

The constructed records are marked `source=constructed` and
`independence=constructed`. They are not physical results and never enter the
formal-positive denominator.

## 7. Pre-collection acceptance checklist (~10 items)

Before the first real pre-collection, verify each item:

1. **Release event.** `t_release` is captured from the release event (gripper
   open accepted and measured width crossing), tz-aware, with a declared clock
   domain.
2. **Frame comparability.** Every candidate frame has a captured timestamp in
   the same clock domain; the first is at/after release and the last is within
   2.0 s. `frame_span_ms`, `release_to_first_ms`, `release_to_last_ms` are all
   recorded separately.
3. **Views.** Side/depth and top views are calibrated and pinned by
   `calibration_id`; the independent GT view is not consumed by the candidate.
4. **Independent truth.** `ground_truth.label` comes from the independent view
   or a blind human review; `independence` and `reviewer` are recorded.
5. **Identity.** `episode_id`, `session_id`, `attempt_id` are unique and
   preserved; related frames are grouped under one episode.
6. **Candidate features.** `bottom_mm`, `dy_mm`, `width_mm`,
   `expected_depth_m`, `tolerance_m`, `bottom_sigma_mm`, `bottom_values_mm`,
   `object_present`, `target_visible`, `object_target_association` and
   `timestamp_class` are present.
7. **Calibration and clock.** Every view has a `calibration_id`; the
   release/frame clock domain and any offset are recorded.
8. **Traceability.** Every input appears in `import_report` with a verdict or a
   specific invalid reason; invalid records are not dropped.
9. **Offline acceptance.** `tools/mve2_import.py --self-test` and
   `tools/mve2_run.py` pass the three constructed cases; `bash
   reproduce_mve2.sh` is reproducible.
10. **Authorization and safety.** The real pre-collection needs a separate,
    explicit, per-session operator authorization; no motion is triggered by the
    importer, the replay or CI; the hardware workflow and stop rules apply.

## 8. Boundary

This contract is offline. It does not collect, does not move the arm and does
not validate a physical rate. The constructed cases exercise the import and
validation logic; the first real pre-collection still requires the checklist
above and a separately authorized session.
