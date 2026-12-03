# 20261203-piper-v11-sim-sync

Evidence for the v1.1 finger/camera/tray sync and the B12 placement audit:
[`references/manipulation/piper-v11-sim-sync.md`](../../references/manipulation/piper-v11-sim-sync.md).

| Path | What it is |
|---|---|
| `sim_sync_09/A1_changes.md`, `A1_mesh_checks.txt`, `A1_source.diff` | Change list, mesh mtime/MD5, source diff |
| `sim_sync_09/summary_A.md`, `summary_B.md` | A/B audit summaries; B section is 1124-100 |
| `sim_sync_09/A2_gripper.json`, `A3_tray.json`, `A4_*`, `A5_render.json` | Gripper/tray measurements and replay/render checks |
| `sim_sync_09/B12/placement.json` | 101 episodes: vision xy/yaw, B/C, grip frames, fk_z |
| `sim_sync_09/B12/survey.json`, `replay_results.json`, `view_metrics.json`, `native_fk.log`, `views.log` | B12 replay and vision/FK comparison |
| `sim_sync_13/placement.json` | Same structure; per-episode box pose source for the replay experiments |
| `sim_sync_13/diagnosis.json`, `diagnosis_geometry_crosscheck.json` | 0/101 geometry/contact crosscheck |

Source: `ums-5090@192.168.5.37` `~/wyt/piper_kit/runs/{sim_sync_09,sim_sync_13}`.
Excluded here: `images/*.png`, `B12/*.png`, `traj/*.npz`, and
`geometry_before.json` (29.8 MB); the originals remain on 5090. No weights or
dataset bodies are included. The staging copy and hashes are in the project
workspace `phase1-piperx-absorb/` (`LEDGER.md` A15,
`manifest/5090-wyt-piper-kit.sha256`).
