# JCR-MMR-002-AGX instruction-grasp delivery docs (10 records, sanitized)

- **Source**: 5090 `~/jcr-mmr-002agx/jcr-mmr-002agx/docs/` (2026-10-31 / 11-01; owner's work)
- **Access**: 2026-12-03; read the 10 docs and the JCR-MMR-002-Agent handoff; **not** re-run
- **Local copy**: [experiments/20261031-jcr-mmr-002-instruction-grasp-agx/](../../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/README.md)
  (the 10 sanitized docs, [result.md](../../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/result.md))
- **Related**: [jcr-mmr-002-5090-handoff.md](jcr-mmr-002-5090-handoff.md) (the JCR-MMR-002-Agent 1015 handoff),
  [the absorption report](../../reports/20261203-jcr-mmr-002-instruction-grasp-absorption.md)

## Records

| Doc | What it records |
|---|---|
| `20261101_final_delivery.md` | One-page handoff: goal, status, deployment matrix |
| `20261031_final_solution.md` | Full solution: problem, architecture, results |
| `20261031_instruction_grasp_report.md` | Stage report: detection/selection/ACT/relocate/wrist |
| `20261031_target_cond_act_experiments.md` | Offline target-conditioned ACT experiments |
| `20261031_deploy_checklist.md` | Real-robot dry-run/deploy checklist |
| `20261031_data_collection_plan.md` | Data-collection plan |
| `20261031_2080ti_migration.md` | 2080Ti migration and Monday scripts |
| `20261031_monday_quickcard.md`, `20261101_monday_runbook.md` | Monday pilot quickcard/runbook |
| `agent_layer_design.md` | Agent layer: 7 tools, target_spec, timed chunk |

Two linked records (`20261030_act_offline_eval.md`,
`20261031_sim_target_token.md`) and `assets/demo_pipeline.png` are not in the
extracted docs tree; their links were replaced with a note.

## Key facts

- Brand detection 99.83% (25,844 frames, 4 brands); instruction selection
  95.2%/99.4%; wrong brand 0; brand absent rejected 63/63; same-brand lane prior
  97.8% vs max-conf 22.8%.
- ACT vs MLP tie (ACT −35.6% vs MLP v3 −36.4%); fusion rejected (closed-loop
  sign reversal). ACT is vision-only; wrist cameras ≈80%; coordinate-token M7
  rejected.
- Relocate: base 0.06–0.26; M6 0.56–0.73; M14 0.696/0.652.
- Wrist verification 93.7% correct; wrong-brand 61/63 blocked, 0/63 passed.
- Wrist scale 1.3×: base +53%, M14 +85%, M13 +7.7%; physical alignment required.
- Closed-loop sim (K10, erase): M14 0.1866, base 0.2310, M6 0.2079, M12 0.2576,
  M13 0.2339. Deployment: on-lane M14+erase, base fallback, off-lane M6+mark,
  M13 rescue.
- The 2080Ti took over when the 5090 was shut down; the real-robot acceptance
  was still pending on 2026-11-01 (Monday pilot 60/150; B1/B2 blockers).

## Sanitization

`10.51.*`/`192.168.*` → `<site-ip>`; `/home/ums-*`/`/home/ti5robot` →
`/home/<site-user>`; Windows user paths → `<windows-user>`; SSH key path →
`<ssh-key>`; the user id → `<user>`. The experiment docs are the sanitized
copies; no credentials were present.

## Boundaries

- The `1012-color` corpus (63 eps) is Owner-Teleop-collected and internal-only
  (`consent: not recorded`, `redistribution: none`).
- The ACT checkpoints (789 MB), the detector weights and the scripts are **not**
  absorbed. YOLO-World is AGPL-3.0; DINOv2 code is Apache-2.0 (weight card TBD).
- The docs are the owner's internal delivery records; the numbers are not
  independently re-run, and real-robot performance remains unverified.
