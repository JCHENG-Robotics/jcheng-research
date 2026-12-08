# MVE-2 end-to-end acceptance

| Case | Source | Status | Validation reason | B | B+spatial | B+spatial+temporal | Temporal reason | Result |
|---|---|---|---|---|---|---|---|---|
| mve2-constructed-stable-seated | constructed | valid |  | success | success | success | spatial_success_window_ok | PASS |
| mve2-constructed-missing-release | constructed | invalid | release_time_missing | success | success | unknown | release_time_missing | PASS |
| mve2-constructed-rebound | constructed | valid |  | success | success | failure | rebound_in_window | PASS |
