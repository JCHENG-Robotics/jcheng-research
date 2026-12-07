# MVE-1 v2 replay summary — B / B+spatial / B+spatial+temporal

Records: 14 · assessable: 6 · positive: 0 · negative: 5 · unknown: 1 · independent-GT: 0

| Classifier | False advance | Recall | Coverage | Negative coverage | Unknown | p50 / p95 latency |
|---|---|---|---|---|---|---|
| A (command completion) | 5/5 (100.0%) | 0/0 NOT_ESTIMABLE | 6/6 (100.0%) | 5/5 (100.0%) | 0/6 (0.0%) | 0 ms / 0 ms (n=6, missing=0) |
| B (original single-point geometric) | 2/5 (40.0%) | 0/0 NOT_ESTIMABLE | 2/6 (33.3%) | 2/5 (40.0%) | 4/6 (66.7%) | 6595 ms / 6996 ms (n=2, missing=0) |
| B+spatial | 0/5 (0.0%) | 0/0 NOT_ESTIMABLE | 4/6 (66.7%) | 4/5 (80.0%) | 2/6 (33.3%) | 6595 ms / 6996 ms (n=2, missing=2) |
| B+spatial+temporal | 0/5 (0.0%) | 0/0 NOT_ESTIMABLE | 4/6 (66.7%) | 4/5 (80.0%) | 2/6 (33.3%) | 6595 ms / 6996 ms (n=2, missing=2) |

## Paired verdicts and change attribution

| Episode | GT | A | B | B+spatial | B+spatial+temporal | Changed by |
|---|---|---|---|---|---|---|
| 20261201-P01 | unknown | success (command_completed) | unknown (no_post_release_measurement) | unknown (no_valid_spatial_verdict) | unknown (spatial:no_valid_spatial_verdict) | none |
| 20261201-P03 | failure | success (command_completed) | unknown (no_post_release_measurement) | failure (post_release_outside_target) | failure (spatial:post_release_outside_target) | spatial |
| 20261201-P04 | failure | success (command_completed) | unknown (no_post_release_measurement) | failure (post_release_outside_target) | failure (spatial:post_release_outside_target) | spatial |
| 20261204-P01 | failure | success (command_completed) | unknown (no_post_release_measurement) | unknown (no_valid_spatial_verdict) | unknown (spatial:no_valid_spatial_verdict) | none |
| 20261206-P03 | failure | success (command_completed) | success (depth_within_tolerance) | failure (lateral_offset) | failure (spatial:lateral_offset) | spatial |
| 20261206-P04 | failure | success (command_completed) | success (depth_within_tolerance) | failure (lateral_offset) | failure (spatial:lateral_offset) | spatial |

Historical episodes where spatial evidence changed B: 4.
Historical episodes where temporal evidence changed B+spatial: 0.

## Constructed / simulated state logic

| Case | Class | B (expected) | B+spatial (expected) | B+spatial+temporal (expected) | Changed by |
|---|---|---|---|---|---|
| constructed-side-seated-single | constructed | success (match; expected success) | success (match; expected success) | unknown (match; expected unknown) | temporal |
| constructed-side-seated-window | constructed | success (match; expected success) | success (match; expected success) | success (match; expected success) | none |
| constructed-side-rim44 | constructed | failure (match; expected failure) | failure (match; expected failure) | failure (match; expected failure) | none |
| constructed-side-rim24 | constructed | failure (match; expected failure) | failure (match; expected failure) | failure (match; expected failure) | none |
| constructed-side-empty | constructed | failure (match; expected failure) | failure (match; expected failure) | failure (match; expected failure) | none |
| sim-slot-center | simulated | success (match; expected success) | success (match; expected success) | success (match; expected success) | none |
| sim-slot-offset2mm | simulated | unknown (match; expected unknown) | failure (match; expected failure) | failure (match; expected failure) | spatial |
| sim-demo-chain | simulated | success (match; expected success) | failure (match; expected failure) | failure (match; expected failure) | spatial |
| synthetic-seated-stable | synthetic | success (match; expected success) | success (match; expected success) | success (match; expected success) | none |
| synthetic-rebound | synthetic | success (match; expected success) | success (match; expected success) | failure (match; expected failure) | temporal |
| synthetic-stale | synthetic | success (match; expected success) | success (match; expected success) | unknown (match; expected unknown) | temporal |
| synthetic-occluded | synthetic | success (match; expected success) | success (match; expected success) | unknown (match; expected unknown) | temporal |

Constructed cases where spatial evidence changed B: 2.
Constructed cases where temporal evidence changed B+spatial: 4.

B matches: True; spatial matches: True; temporal matches: True.
