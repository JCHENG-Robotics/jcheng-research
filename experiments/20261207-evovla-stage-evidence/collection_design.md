# MVE-2 collection design — release-triggered tray stage evidence

> Status: **design only; NOT RUN.** Date: 2026-12-07. This file is a handoff
> for a future, separately authorized supervised session. It does not authorize
> motion, does not change a runtime and does not claim a hardware result.
> Parent experiment: [MVE-1](design.md) / [follow-up](design_followup.md).

## 1. Objective

Collect the evidence the historical corpus lacks: independently labelled
seated/not-seated releases, captured timestamps, and a short post-release
window that starts at the release event.

The question is whether **B+spatial+temporal** keeps zero false advance on
independent negatives and reaches the pre-registered recall/coverage on
independent positives. The historical replay cannot answer it: 0 positives,
5 negatives, 0 independent labels.

## 2. Trigger and timing

| Item | Requirement |
|---|---|
| Release event | The gripper-open command is accepted **and** the measured gripper width crosses the release threshold; record `t_release` from the same clock as the cameras |
| Pre-trigger | A ring buffer of at least 0.5 s before `t_release` |
| Post-release | Record the first **2.0 s** after `t_release` at 10–30 Hz |
| Timestamp source | Sensor capture time, not file mtime; record the clock domain and the host/sensor offset |
| Window span | The candidate window duration is measured from the frame timestamps; report it separately from `t_now − t_release` |
| Missing trigger | If the release event cannot be established, the episode is `unknown`; do not synthesize a release time |

The 2.0 s window is chosen to cover the immediate rebound/slide-out that the
historical after-run crops could not time. The candidate's decision may use the
whole window; the latency report must state the window span and the release-to-
verdict time separately.

## 3. Views and calibration

| View | Role | Requirement |
|---|---|---|
| Top view | object–target association, slot identity | existing calibrated top camera; pin `calibration_id` |
| Side/depth view | height and lateral offset | existing D435i side-depth; pin the reference and `|dy|`/`|dz|` bounds |
| Independent view | ground truth | a second calibrated view **not consumed by the candidate**, or an independent human review of the raw frames |

Rules:

- One process owns each camera; do not add a second consumer to a camera that
  already has an owner.
- Pin the camera extrinsics, the slot reference, the tray geometry and the
  calibration version in the episode record.
- If the independent view shares the candidate's lens or calibration, it is not
  independent; label it `convergent`, not `independent`.

## 4. Ground truth

- The observer is blind to the candidate output, the A/B/S/T verdicts and the
  reason codes.
- Labels: `seated`, `rim_blocked`, `lateral_offset`, `wrong_slot`, `rebound`,
  `unknown`.
- A label needs a physical observation: an independent view, a calibrated
  height/lateral measurement, or an operator's direct visual check recorded
  before seeing the classifier output. `COMPLETED`, `insert_ok` and the
  candidate's own `seated` are **not** ground truth.
- Record the label source, the independence grade (`independent`, `convergent`,
  `operator`, `researcher`, `none`) and the reviewer.
- If two reviewers disagree, keep the disagreement and the adjudication; do not
  force a label.

## 5. Categories and sample size

| Category | Target | Notes |
|---|---:|---|
| Seated | 30 | a full release into the slot, independent label |
| Not seated — rim | ≥8 | tray on/at the rim, not down |
| Not seated — lateral | ≥8 | tray at the right height but laterally off |
| Not seated — wrong slot | ≥8 | tray in a different slot/position |
| Not seated — rebound | ≥6 | tray appears seated at release and moves out within 2 s |
| Invalid / unknown | ≥10 | occlusion, stale/missing timestamp, camera move, missing release event |

The 30/30 positive/negative target is the minimum for the formal comparison.
If a category is short, report the actual count and the coverage gap; do not
merge categories to reach a denominator. Same-session attempts are correlated;
report the session/cluster structure and do not treat frames as independent.

## 6. Episode record

**Import contract:** the concrete record schema, field mapping and validation
rules are in [collection_import.md](collection_import.md). Feed records through
`tools/mve2_run.py`; `replay.py` alone does not accept this record. The snippet
below is the minimum shape.

```json
{
  "episode_id": "...",
  "session_id": "...",
  "attempt_id": "...",
  "source": "pre_collection",
  "clock_domain": "utc",
  "t_release": "2026-12-07T12:00:00.000Z",
  "command_outcome": "COMPLETED",
  "views": {
    "side_depth": {"source": "...", "calibration_id": "...", "clock_domain": "utc",
      "frames": [{"t": "2026-12-07T12:00:00.100Z", "path": "..."}]},
    "top": {"source": "...", "calibration_id": "...", "clock_domain": "utc",
      "frames": [{"t": "2026-12-07T12:00:00.400Z", "path": "..."}],
      "association": "inside_target"},
    "independent": {"source": "...", "calibration_id": "...", "role": "ground_truth_only",
      "frames": [{"t": "2026-12-07T12:00:00.400Z", "path": "..."}]}
  },
  "candidate_features": {
    "bottom_mm": 4.46, "dy_mm": 0.0, "width_mm": 128.0,
    "bottom_sigma_mm": 0.05, "bottom_values_mm": [4.45, 4.46, 4.46, 4.45],
    "expected_depth_m": 0.00446, "tolerance_m": 0.002,
    "object_present": true, "target_visible": true,
    "scene_shift": false, "mask_fragmented": false,
    "object_target_association": "inside_target", "timestamp_class": "captured"
  },
  "ground_truth": {
    "label": "seated", "source": "...", "independence": "independent",
    "reviewer": "...", "reviewed_at": "..."
  }
}
```

Key differences from the earlier conceptual example:

- `views` is an object with `side_depth`, `top`, `independent`; each frame is
  an object with a captured `t` and a `path`.
- `clock_domain` is declared and the release/frame timestamps are tz-aware.
- `candidate_features` includes the expected depth, tolerance, bottom values,
  association and timestamp class.
- The importer computes `frame_span_ms` and `release_to_first/last_ms`; a
  missing release or an invalid window is preserved as an explicit `unknown`
  reason, not dropped.
- The independent view and `ground_truth` are evaluation-only.

Raw images and bags stay outside the research repository. The research record
contains the derived manifest, hashes and the replay output only.

## 7. Candidate and control

- **B:** the existing `verify_insertion` depth/side-contour branch, unchanged.
- **S:** B + finite `dy` + `|dy| ≤ 3.0 mm` + source-valid object–target
  association + over-insertion/rim-block.
- **T:** S + window validity, captured timestamp, invalidation and rebound.

Freeze the thresholds before the session. The candidate is evaluated on the
same episodes; it never consumes the independent view or the GT label.

## 8. Acceptance and failure criteria

Pre-register before the session:

| Metric | Target |
|---|---|
| False advance on independent negatives | **0** (report the one-sided 95% upper bound) |
| True-success recall on independent positives | **≥90%** |
| Decision coverage | **≥80%** |
| Unknown rate | report; a high unknown rate is a negative result |
| Regression vs S | report every paired B / S / T change |
| Latency | report window span and release-to-verdict separately; p50/p95 |

The session fails if:

- the independent label is unavailable for more than the pre-registered
  fraction;
- the candidate consumes the independent view or the GT label;
- the camera/slot reference moves between release and the window;
- a safety stop/latch occurs; the affected episode is `unknown`, not dropped;
- the sample is too small; the result is `inconclusive`, not a pass.

## 9. Safety and authorization

- Every motion needs a separate, explicit, per-session operator authorization.
  This design does not grant it.
- The session follows `.github/docs/hardware-workflow.md` and the PiPER cell
  safety rules: lease, deadman, limits, stop latch, no e-stop claim.
- Do not restart the vendor container; do not auto-run motion from CI or a
  script.
- Check the cell is clear before the first run; the tray/gripper path is the
  operator's responsibility.

## 10. Data handling

- Raw images, bags and videos stay in the authorized evidence location, not in
  `jcheng-research`.
- Commit the derived manifest, source hashes, split, thresholds and replay
  output.
- Version the calibration, camera, tool and tray geometry with the manifest.
- The 2.0 s window is a design parameter; the actual measured span comes from
  the captured timestamps, not from the file write time.

## 11. Scope

This document is a design and handoff only. It does not execute, does not
collect and does not claim a hardware result. The current round remains offline
replay, constructed samples and documentation.
