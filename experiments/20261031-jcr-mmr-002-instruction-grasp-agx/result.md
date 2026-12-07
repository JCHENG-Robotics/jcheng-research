# JCR-MMR-002-AGX instruction-grasp — result summary

From the 10 sanitized docs in [docs/](docs/) and the
[record](../../references/system/jcr-mmr-002-agx-docs.md). **Not re-run**: these are the
owner's delivery numbers (offline + closed-loop sim, 2026-10-31/11-01); the
real-robot acceptance was still pending.

## Key numbers

| Claim | Value | Source |
|---|---|---|
| Brand detection | **99.83%** (25,844 frames, 4 brands) | instruction_grasp_report §1.1 |
| Instruction selection (brand present) | **95.2%** (188 trials); wrong brand **0** | final_solution §0 |
| Instruction selection (5 requested bottles) | **99.4%** (540 inserted bottles) | instruction_grasp_report |
| Brand absent → correct rejection | **63/63** | final_solution §0 |
| Same-brand two bottles | lane prior **97.8%** vs max-conf 22.8% | instruction_grasp_report |
| ACT vs MLP | **tie**: ACT −35.6% vs MLP v3 −36.4% (same harness) | instruction_grasp_report |
| ACT + MLP fusion | rejected; closed-loop sign reversal | instruction_grasp_report |
| ACT input | pure vision; state ±0.5σ → 0.01–0.29%; wrist ≈80%; M7 coordinate token rejected | final_delivery §2 |
| Relocate (new shelf position) | base 0.06–0.26; M6 **0.56–0.73**; M14 0.696/0.652 | final_delivery §3 |
| Wrist brand verification | 93.7% correct / 3.2% misjudge / 3.2% no-detect; wrong-brand **61/63 blocked, 0/63 passed** | instruction_grasp_report |
| Wrist scale 1.3× | base **+53%**; M14 +85%; M13 **+7.7%**; physical alignment required | final_delivery §3 |
| Closed-loop sim (K10, erase) | M14 **0.1866**; base 0.2310; M6 0.2079; M12 0.2576; M13 0.2339 | final_delivery §3 |
| Deployment | on-lane M14+erase; base fallback; off-lane M6+mark; M13 rescue for wrist scale | final_delivery §4 |
| Real robot | **not started** (2026-11-01); Monday pilot 60/150; B1/B2 blockers | deploy_checklist, final_delivery |

## Narrative

The original `1012-color` data (63 episodes, one bottle per episode) let the
policy grasp the bottle in front of it but not follow a brand instruction. The
delivery therefore moved the "which bottle" decision out of the policy: an
instruction parser + YOLO-World detector + lane prior + target tracker selects
the bottle, an image edit (erase the others) restores the training distribution,
and ACT only executes the grasp. The ACT policy is vision-only; the wrist camera
dominates. The `1015` Owner-Teleop corpus (41 episodes) and the offline annotation
pipeline are a separate, later stage (see
[`docs/OWNER-TELEOP-JCR-MMR-002.md`](https://github.com/JCHENG-Robotics/jcheng-learning/blob/main/docs/OWNER-TELEOP-JCR-MMR-002.md)
in the learning repository).

## Caveats

- The docs are the owner's internal delivery records; the numbers are not
  independently re-run here.
- Two linked records (`20261030_act_offline_eval.md`,
  `20261031_sim_target_token.md`) and `assets/demo_pipeline.png` are not in the
  extracted docs tree.
- The ACT checkpoints (789 MB), the detector weights and the `1012-color` data
  are **not** absorbed; the dataset is internal-only, YOLO-World is AGPL-3.0.
- Real-robot claims are explicitly unverified.

**Evidence grade: C** (documentary; owner's delivery docs, no independent
re-run). Real-robot performance remains unverified.
