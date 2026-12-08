# MVE-2 mixed-input denominator acceptance

The mixed fixture is a contract test, not a physical result. It contains real-like records, one constructed record, one fixture with a traceable cross-domain conversion, invalid real-like records and a duplicate `episode_id`.

| Check | Actual | Expected | Result |
|---|---|---|---|
| inputs | 11 | 11 | PASS |
| valid | 4 | 4 | PASS |
| invalid | 5 | 5 | PASS |
| duplicates | 2 | 2 | PASS |
| assessable | 9 | 9 | PASS |
| not_assessable | 2 | 2 | PASS |
| formal_eligible | 2 | 2 | PASS |
| constructed | 1 | 1 | PASS |
| fixture | 1 | 1 | PASS |
| conflicts | 1 | 1 | PASS |
| formal_positives | 1 | 1 | PASS |
| formal_negatives | 1 | 1 | PASS |
| formal_temporal_fa | (0, 1) | (0, 1) | PASS |
| formal_temporal_recall | (1, 1) | (1, 1) | PASS |
| constructed_temporal_recall | (1, 1) | (1, 1) | PASS |
| invalid_temporal_success | 0 | 0 | PASS |
| conversion_fixture_valid | 1 | 1 | PASS |
| conversion_fixture_temporal_success | 1 | 1 | PASS |
| conversion_fixture_conversions | 1 | 1 | PASS |
