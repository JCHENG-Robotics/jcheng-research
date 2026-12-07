# JCR-MMR-002-AGX instruction-grasp delivery (2026-10-31 / 11-01)

- **Type**: absorbed delivery docs (10 records, sanitized); reference only
- **Source**: 5090 `~/jcr-mmr-002agx/jcr-mmr-002agx/docs/` (owner's work; 2026-10-31/11-01)
- **Related**: [result.md](result.md),
  [`references/system/jcr-mmr-002-agx-docs.md`](../../references/system/jcr-mmr-002-agx-docs.md),
  the [JCR-MMR-002-AGX absorption report](../../reports/20261203-jcr-mmr-002-instruction-grasp-absorption.md)

The docs are the JCR-MMR-002-AGX delivery record for the instruction-conditioned bottle
grasp: the detector + instruction selection + front-end + ACT pipeline, the
2080Ti migration, the Monday pilot, the deploy checklist and the agent layer.
They are **not** a re-run and the real-robot acceptance was still pending on
2026-11-01.

## Sanitization

Site-specific identifiers are replaced: `10.51.*`/`192.168.*` addresses →
`<site-ip>`, `/home/ums-*`/`/home/ti5robot` → `/home/<site-user>`, Windows user
paths → `<windows-user>`, the SSH key path → `<ssh-key>`, the user id →
`<user>`. Two linked records (`20261030_act_offline_eval.md`,
`20261031_sim_target_token.md`) and `assets/demo_pipeline.png` are **not** in
the extracted docs tree; their links are replaced with a note.

## Records

| File | What it is |
|---|---|
| `docs/20261101_final_delivery.md` | The one-page handoff: goal, status, deployment matrix |
| `docs/20261031_final_solution.md` | The full solution: problem, architecture, results |
| `docs/20261031_instruction_grasp_report.md` | The stage report: detection/selection/ACT/relocate/wrist results |
| `docs/20261031_target_cond_act_experiments.md` | The offline target-conditioned ACT experiments |
| `docs/20261031_deploy_checklist.md` | The real-robot dry-run/deploy checklist |
| `docs/20261031_data_collection_plan.md` | The data-collection plan |
| `docs/20261031_2080ti_migration.md` | The 2080Ti migration and the Monday scripts |
| `docs/20261031_monday_quickcard.md`, `docs/20261101_monday_runbook.md` | The Monday pilot quickcard/runbook |
| `docs/agent_layer_design.md` | The Agent layer (7 tools, target_spec, timed chunk) |

## Boundaries

The `1012-color` corpus is Owner-Teleop-collected and internal-only; the ACT checkpoints
(789 MB) and detector weights are **not** absorbed; YOLO-World is AGPL-3.0. See
[result.md](result.md) for the key numbers and caveats.
