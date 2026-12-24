# Retrospective review protocol · 24 December 2026

How does including every saved attempt affect the fraction of passes for each slot and starting condition? We tested whether the original summary excluded unsuccessful attempts. The review took place after collection, without a pre-registered comparison.

## Scope and method

The prototype used a gripper to place a transparent tray in one of four slots. The workstation estimated each slot pose separately. Overhead and side views supported the seating check. A third view supported alignment at hover. Slot, starting condition and control strategy varied. The log spans development revisions, so the windows do not isolate the effect of a strategy change.

1. Identify the private L0 archive with the [SHA-256 list](logs/sources.sha256) and verify its internal manifest. Read the 38 distinct entries in the frozen run log in file order. Keep backfilled rows. Exclude the backup copy and the summary from the attempt count.
2. Preserve the B2 window and the A2 strategy boundary recorded at freeze time. The last seven A2 entries form a subset of the A2 history. Count each entry once.
3. Compare all rows with the subset included in the original summary. For each slot and starting condition, divide passes by **all** records in that group, including aborts. Leave groups without samples unevaluated.
4. Accept the transcription if the filtered rows reproduce the saved summary's totals by slot and mode, every row maps once and the disjoint groups sum to 38. Investigate any discrepancy before reporting.

## Public data dictionary

| Field | Meaning |
|---|---|
| `record` | Sequential review ID in frozen file order |
| `slot` | Target slot, A2 or B2 |
| `window` | `b2_window` for R01–R22, `a2_earlier` for R23–R31, `a2_latest` for R32–R38 |
| `mode` | `full` starts with pickup. `continue` starts at hover with the tray already held. |
| `origin` | `workbench` for direct entries and `backfill` for entries added retrospectively |
| `outcome` | `pass` means the saved success flag is true. `abort` means motion did not complete. `unconfirmed` means motion completed and seating did not pass the final recorded check. |
| `in_summary` | `yes` if the old summary included the record, otherwise `no` |

The [CSV](data/verdicts.csv) retains only these seven fields. Source digests identify the private inputs for authorized reviewers. Public readers can recount the entries but cannot independently inspect the physical placements. The review changed no robot state. A correction would supersede this entry in Git while preserving the private snapshot.
