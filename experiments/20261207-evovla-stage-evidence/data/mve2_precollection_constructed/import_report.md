# MVE-2 import + replay

Inputs: 3 · valid: 2 · invalid: 1 · duplicates: 0 · assessable: 3 · not assessable: 0 · formal-eligible: 0 · constructed: 3 · fixture: 0

| Episode | Source | Class | Status | Reason | Formal | GT | B | B+spatial | B+spatial+temporal | Changed by | Candidate-only | Frame span ms | Release→first ms | Release→last ms | Time source | Depth sequence |
|---|---|---|---|---|---|---|---|---|---|---|---|---:|---:|---:|---|---|
| mve2-constructed-stable-seated | constructed | constructed | valid |  | False | success | success | success | success (spatial_success_window_ok) | none | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mve2-constructed-missing-release | constructed | constructed | invalid | release_time_missing | False | success | success | success | unknown (release_time_missing) | temporal | pass | 300.0 | None | None | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
| mve2-constructed-rebound | constructed | constructed | valid |  | False | failure | success | success | failure (rebound_in_window) | temporal | pass | 300.0 | 100.0 | 400.0 | sensor_capture / sensor_capture / sensor_capture | candidate_features.bottom_values_mm (4/4) |
