# JCR-MMR-002-AGX instruction-grasp absorption — 2026-12-03

- **Status**: draft; reference absorption; docs sanitized; **not re-run**
- **Theme**: system (cross: manipulation, learning, perception)
- **Records**: [jcr-mmr-002-agx-docs](../references/system/jcr-mmr-002-agx-docs.md),
  [jcr-mmr-002-5090-handoff](../references/system/jcr-mmr-002-5090-handoff.md)
- **Experiment**: [20261031-jcr-mmr-002-instruction-grasp-agx](../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/README.md)
  (the 10 sanitized docs + [result.md](../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/result.md))

## Scope

The JCR-MMR-002-AGX instruction-grasp delivery: the detector + instruction parser +
front-end + ACT pipeline, the 2080Ti migration, the Monday pilot, the deploy
checklist and the agent layer. The docs are the owner's internal delivery
records from 2026-10-31/11-01. The JCR-MMR-002-Agent `1015` handoff (a separate, later
stage) is the second record.

## What the docs report

- Detection 99.83% (25,844 frames, 4 brands); instruction selection 95.2%/99.4%;
  wrong brand 0; brand absent rejected 63/63; same-brand lane prior 97.8%.
- ACT vs MLP tie; fusion rejected (closed-loop sign reversal); ACT is
  vision-only (state ±0.5σ → 0.01–0.29%; wrist ≈80%; coordinate token rejected).
- Relocate: base 0.06–0.26, M6 0.56–0.73, M14 0.696/0.652.
- Wrist verification 93.7%; wrong-brand 61/63 blocked, 0/63 passed. Wrist scale
  1.3×: base +53%, M14 +85%, M13 +7.7%; physical alignment required.
- Closed-loop sim: M14 0.1866, base 0.2310, M6 0.2079, M12 0.2576, M13 0.2339.
- Real robot **not started** on 2026-11-01; Monday pilot 60/150; B1/B2 blockers.

## Absorbed / not absorbed

| Absorbed | Not absorbed |
|---|---|
| the 10 sanitized docs | ACT checkpoints (789 MB, `ckpt/`) |
| the JCR-MMR-002-Agent 1015 handoff (sanitized) | detector weights (`yolov8*-worldv2.pt`) |
| the record + experiment README/result | `1012-color` / `1015` datasets |
| | the JCR-MMR-002-AGX `scripts/` and `offline_annot/` (P2) |
| | the two linked records not in the docs tree (`20261030_act_offline_eval.md`, `20261031_sim_target_token.md`) and `assets/demo_pipeline.png` |

## Boundaries

- The `1012-color` and `1015` corpora are Owner-Teleop/owner-collected and internal-only
  (`consent: not recorded`, `redistribution: none`).
- Ultralytics YOLO-World is AGPL-3.0; DINOv2 code is Apache-2.0 (weight card
  TBD). No weights are in the repository.
- The docs are the owner's delivery records; the numbers are not independently
  re-run and the real-robot performance is unverified. Evidence grade **C**
  (documentary).

## Next

- The optional `jcheng-learning` annotation/QA code (`annot` extra, PR #32) and
  the `jcheng-perception` bottle-brand docs (PR #80) are the JCR-MMR-002 P1 landings.
- A 1015 annotate smoke and any JCR-MMR-002-AGX re-run remain external/unauthorised.
- Other JCR-MMR-002 open items: the `ums-piper` recording-config checklist (blocked on
  host access) and the JCR-MMR-002 `scripts`/audit script (P2).

## Related

- [JCR-MMR-002-AGX docs record](../references/system/jcr-mmr-002-agx-docs.md)
- [JCR-MMR-002-Agent 1015 handoff](../references/system/jcr-mmr-002-5090-handoff.md)
- [JCR-MMR-002 P1 code: jcheng-learning PR #32](https://github.com/JCHENG-Robotics/jcheng-learning/pull/32)
- [JCR-MMR-002 perception docs: jcheng-perception PR #80](https://github.com/JCHENG-Robotics/jcheng-perception/pull/80)
