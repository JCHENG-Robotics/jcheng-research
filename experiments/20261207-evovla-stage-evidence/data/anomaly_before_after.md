# Invalid-input before/after

| Case | Input | v1 (before) | v2 (after) | v2 reason |
|---|---|---|---|---|
| `valid_seated` | valid seated control | success (b_success_plus_temporal:depth_within_tolerance) | success | spatial_success_window_ok |
| `valid_lateral` | valid lateral over-threshold control | failure (lateral_offset) | failure | spatial:lateral_offset |
| `missing_dy` | depth mode missing dy_mm | success (b_success_plus_temporal:depth_within_tolerance) | unknown | spatial:lateral_missing |
| `nan_dy` | dy_mm = NaN | success (b_success_plus_temporal:depth_within_tolerance) | unknown | spatial:lateral_non_finite |
| `negative_window` | window_span_ms = -1 | success (b_success_plus_temporal:depth_within_tolerance) | unknown | window_span_negative |
| `negative_window_with_lateral` | negative window plus a valid lateral failure | failure (lateral_offset) | failure | spatial:lateral_offset |
