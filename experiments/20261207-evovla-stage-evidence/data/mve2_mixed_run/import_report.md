# MVE-2 import + replay

Inputs: 11 · valid: 4 · invalid: 5 · duplicates: 2 · assessable: 9 · not assessable: 2 · formal-eligible: 2 · constructed: 1 · fixture: 1

| Episode | Source | Class | Status | Reason | Formal | GT | B | B+spatial | B+spatial+temporal | Changed by | Candidate-only | Frame span ms | Release→first ms | Release→last ms | Time source | Depth sequence |
|---|---|---|---|---|---|---|---|---|---|---|---|---:|---:|---:|---|---|
| mixed-real-seated-a | pre_collection | real | duplicate | duplicate_episode_id | False | success | unknown | unknown | unknown (not_assessable:duplicate_episode_id) | none | not_run | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-real-seated-a | pre_collection | real | duplicate | duplicate_episode_id | False | success | unknown | unknown | unknown (not_assessable:duplicate_episode_id) | none | not_run | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-real-seated-b | pre_collection | real | valid |  | True | success | success | success | success (spatial_success_window_ok) | none | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-real-rebound | pre_collection | real | valid |  | True | failure | success | success | failure (rebound_in_window) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-constructed-stable | constructed | constructed | valid |  | False | success | success | success | success (spatial_success_window_ok) | none | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-missing-side-calibration | pre_collection | real | invalid | side_depth_calibration_missing | False | success | success | success | unknown (side_depth_calibration_missing) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-missing-depth-sequence | pre_collection | real | invalid | depth_sequence_missing | False | success | success | success | unknown (depth_sequence_missing) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture |  (0/4) depth_sequence_missing |
| mixed-depth-sequence-mismatch | pre_collection | real | invalid | depth_sequence_frame_mismatch | False | success | success | success | unknown (depth_sequence_frame_mismatch) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture |  (3/4) depth_sequence_frame_mismatch |
| mixed-depth-sequence-nonfinite | pre_collection | real | invalid | depth_sequence_non_finite | False | success | success | success | unknown (depth_sequence_non_finite) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture |  (4/4) depth_sequence_non_finite |
| mixed-cross-domain-no-conversion | pre_collection | real | invalid | clock_domain_mismatch | False | success | success | success | unknown (clock_domain_mismatch) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mixed-cross-domain-with-conversion | fixture | fixture | valid |  | False | success | success | success | success (spatial_success_window_ok) | none | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |

## Duplicate episode_id conflicts

- `mixed-real-seated-a` at input indices [0, 1]: all records retained for audit and excluded from the denominators.
