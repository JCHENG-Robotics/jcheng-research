# MVE-1 replay summary

Records: 14 · assessable: 6 · positive: 0 · negative: 5 · unknown: 1 · independent-GT: 0

| Classifier | False advance | Recall | Coverage | Negative coverage | Unknown | p50 / p95 latency |
|---|---|---|---|---|---|---|
| A | 5/5 (100.0%) | 0/0 NOT_ESTIMABLE | 6/6 (100.0%) | 5/5 (100.0%) | 0/6 (0.0%) | 0 ms / 0 ms (n=6, missing=0) |
| B | 2/5 (40.0%) | 0/0 NOT_ESTIMABLE | 2/6 (33.3%) | 2/5 (40.0%) | 4/6 (66.7%) | 6595 ms / 6996 ms (n=2, missing=0) |
| C | 0/5 (0.0%) | 0/0 NOT_ESTIMABLE | 4/6 (66.7%) | 4/5 (80.0%) | 2/6 (33.3%) | 6595 ms / 6996 ms (n=2, missing=2) |

## Paired verdicts

| Episode | GT | A | B | C |
|---|---|---|---|---|
| 20261201-P01 | unknown | success (command_completed) | unknown (no_post_release_measurement) | unknown (no_valid_post_release_verdict) |
| 20261201-P03 | failure | success (command_completed) | unknown (no_post_release_measurement) | failure (post_release_outside_target) |
| 20261201-P04 | failure | success (command_completed) | unknown (no_post_release_measurement) | failure (post_release_outside_target) |
| 20261204-P01 | failure | success (command_completed) | unknown (no_post_release_measurement) | unknown (no_valid_post_release_verdict) |
| 20261206-P03 | failure | success (command_completed) | success (depth_within_tolerance) | failure (lateral_offset) |
| 20261206-P04 | failure | success (command_completed) | success (depth_within_tolerance) | failure (lateral_offset) |

## Constructed / simulated state logic

| Case | Class | Expected B | B | Expected C | C |
|---|---|---|---|---|---|
| constructed-side-seated-single | constructed | success | success (match) | unknown | unknown (match) |
| constructed-side-seated-window | constructed | success | success (match) | success | success (match) |
| constructed-side-rim44 | constructed | failure | failure (match) | failure | failure (match) |
| constructed-side-rim24 | constructed | failure | failure (match) | failure | failure (match) |
| constructed-side-empty | constructed | failure | failure (match) | failure | failure (match) |
| sim-slot-center | simulated | success | success (match) | success | success (match) |
| sim-slot-offset2mm | simulated | unknown | unknown (match) | failure | failure (match) |
| sim-demo-chain | simulated | success | success (match) | failure | failure (match) |
| synthetic-seated-stable | synthetic | success | success (match) | success | success (match) |
| synthetic-rebound | synthetic | success | success (match) | failure | failure (match) |
| synthetic-stale | synthetic | success | success (match) | unknown | unknown (match) |
| synthetic-occluded | synthetic | success | success (match) | unknown | unknown (match) |

All B constructed matches: True
All C constructed matches: True
