# 20261203-piper-v11-replay

Evidence for the 1124-100 replay correction:
[`references/manipulation/piper-v11-replay.md`](../../references/manipulation/piper-v11-replay.md).

| File | What it is |
|---|---|
| `replay_arm_source_gap.patch` | Diff of the canonical `wyt/piper_kit/tools/replay_kit.py`: `--arm-source` default state, gap guard, `--bench-dz`, pad diagnostics |
| `full1124_state_summary.md` | 101-episode aggregate: 64 picked / 68 placed / 0 picked-not-placed; joint/gripper RMS; release stats |
| `repro_analysis_variant.md` | 2026-12-04 reproduction with `jcheng-simulation` PR #13 `--scene-variant analysis`; 64/68, per-episode identical |
| `placement_probe.py` | Per-episode box pose from `placement.json` (vision xy, FK yaw, box top = `grip.fk_z + 3 mm`) |
| `classify.py` | Failure classification from `results.json` (contact/no-contact/placed) |
| `grasp_timing.py` | State pad z at `t_c` vs `t_g`; checks the lift between close and stabilization |

Source: `ums-5090@192.168.5.37` `~/rjx/piper_x/dataset/1124-100` (101 episodes,
63,241 frames, 30 Hz) and `~/wyt/piper_kit`. The full per-episode `results.json`
is in the project workspace
`phase1-piperx-absorb/verify-a1/joint_zero_check/full1124_state/` (2026-12-03) and
`full1124_analysis_variant/` (2026-12-04), and on 5090 under
`runs/full1124_state/` and `runs/full1124_analysis/`; it is not copied here
(size).

Key result: raw `action` replay is 0/9 picked; arm `state` + gripper `action` is
64/101 picked and 68/101 placed. The residual 32 are a pad/box top-edge contact
limit of the sim; box macro geometry experiments do not beat the baseline.
`jcheng-simulation` PR #13 makes the analysis scene reproducible with
`--scene-variant analysis`; the 2026-12-04 full run matches the 2026-12-03 run
on every episode.
