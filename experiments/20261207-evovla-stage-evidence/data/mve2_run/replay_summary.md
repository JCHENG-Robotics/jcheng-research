# MVE-2 constructed replay summary

**Constructed fixture; not a physical success rate.** Records: 3 · assessable: 3 · positive: 2 · negative: 1 · independent-GT: 0.

| Group | False advance | Recall | Coverage | Negative coverage | Unknown | p50 / p95 latency |
|---|---|---|---|---|---|---|
| A (command completion) | 1/1 (100.0%) | 2/2 (100.0%) | 3/3 (100.0%) | 1/1 (100.0%) | 0/3 (0.0%) | 0 ms / 0 ms (n=3, missing=0) |
| B (original single-point geometric) | 1/1 (100.0%) | 2/2 (100.0%) | 3/3 (100.0%) | 1/1 (100.0%) | 0/3 (0.0%) | 400 ms / 400 ms (n=2, missing=1) |
| B+spatial | 1/1 (100.0%) | 2/2 (100.0%) | 3/3 (100.0%) | 1/1 (100.0%) | 0/3 (0.0%) | 400 ms / 400 ms (n=2, missing=1) |
| B+spatial+temporal | 0/1 (0.0%) | 1/2 (50.0%) | 2/3 (66.7%) | 1/1 (100.0%) | 1/3 (33.3%) | 400 ms / 400 ms (n=2, missing=0) |

Spatial changes B: 0; temporal changes B+spatial: 2.

The formal subset is empty because the records are constructed (`independence=constructed`); the formal conclusion is inconclusive.
