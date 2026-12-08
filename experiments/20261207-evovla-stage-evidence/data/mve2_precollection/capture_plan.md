# PiPER pre-collection live wiring plan

**Plan only. No hardware is touched by this mode.**

| Item | Value |
|---|---|
| Episode ID | `piper-precol-001` |
| Command ID | `piper-precol-001-open` |
| Gateway | `http://127.0.0.1:8768` |
| Lease scope | `gripper` |
| Open command | `GRIPPER` target `0.0995` m |
| Release threshold | `0.09` m (assumed; pin on site) |
| Feedback | `0x2A8` read-only, interface `can_follower1`, `gripper_at` monotonic |
| Top capture | `depth_capture.py --frames 10` |
| Side capture | `side_depth.py --capture --frames 4` |
| Top calibration | `calib_cell_to_top_20261130` |
| Side calibration | `side_ref_20261205` |
| Independent frame | `servo_session/runs_20261205/side.png` |

## Recorded live signals

- open request start and gateway acceptance times, command_id/episode_id, lease_id, contract hash
- every 0x2A8 frame: opening mm, effort, status, monotonic receipt time
- last below and first crossing of the release threshold, crossing interval
- top frame IDs, depth_us/colour_us, host_us, clock domain, calibration ID
- candidate top frame: same-trial `top_capture/color.png` (override with `--candidate-image`)
- side raw frame IDs, host read times, calibration ID (device time missing)
- independent frame path and SHA-256

## Still missing before a formal verdict

- side D435i device capture time (the v4l2-ctl path writes raw frames only)
- side frame ID to depth value mapping
- top device-to-host boot anchor (host read times are recorded, not a sensor epoch)
- blind annotator label and reviewer
- release threshold pinned from the gripper/tray geometry
- separate per-session operator authorization

## Live command (not executed)

```bash
python3 tools/capture_precollection.py --mode live \
  --root $JCHENG_ROOT \
  --episode-id piper-precol-001 \
  --command-id piper-precol-001-open \
  --interface can_follower1 \
  --gateway-url http://127.0.0.1:8768 \
  --token-file /path/to/gateway-token \
  --contract-yaml /path/to/jcheng-system/configs/contract.yaml \
  --system-pythonpath /path/to/jcheng-system/ros2_ws/src/jcheng_system_core \
  --readonly-pythonpath /path/to/jcheng-vendor/jcheng_vendor \
  --top-capture-command 'python3 depth_capture.py --frames 10 --out {out}' \
  --side-capture-command 'python3 side_depth.py --capture --frames 4 --out {out}' \
  --side-measure-json /path/to/side_measure.json \
  --independent-frame servo_session/runs_20261205/side.png \
  --operator-authorized --execute
```
