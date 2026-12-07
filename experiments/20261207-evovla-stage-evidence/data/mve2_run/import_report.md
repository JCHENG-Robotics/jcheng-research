# MVE-2 import + replay

Inputs: 3 · valid: 2 · invalid: 1 · assessable: 3 · not assessable: 0

| Episode | Source | Status | Reason | GT | B | B+spatial | B+spatial+temporal | Changed by | Candidate-only | Frame span ms | Release→first ms | Release→last ms |
|---|---|---|---|---|---|---|---|---|---|---:|---:|---:|
| mve2-constructed-stable-seated | constructed | valid |  | success | success | success | success (spatial_success_window_ok) | none | pass | 300.0 | 100.0 | 400.0 |
| mve2-constructed-missing-release | constructed | invalid | release_time_missing | success | success | success | unknown (release_time_missing) | temporal | pass | 300.0 | None | None |
| mve2-constructed-rebound | constructed | valid |  | failure | success | success | failure (rebound_in_window) | temporal | pass | 300.0 | 100.0 | 400.0 |
