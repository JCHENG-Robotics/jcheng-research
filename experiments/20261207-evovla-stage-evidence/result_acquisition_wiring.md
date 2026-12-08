# PiPER real-acquisition wiring — offline acceptance

> Status: **acquisition tooling ready; offline acceptance passes; no hardware run.**
> Date: 2026-12-08. Base: `f0488bc`. The constructed fixtures and the
> `ckw_labpick` uncommitted work are preserved. No robot, camera, DDS, serial
> or motion was used in this round.

## 1. Fixture lock

The existing constructed export is now fixed as a fixture at two layers:

1. `tools/export_precollection.py` forces `source=constructed`,
   `trial_class=constructed` and `ground_truth.independence=constructed`,
   regardless of what the manifest claims.
2. The export report records the requested vs forced fields under
   `fixture_lock`.

Regression `manifest_real_variant.json` declares
`source=pre_collection`, `trial_class=real`, `independence=independent`.
The export still writes `source=constructed` / `trial_class=constructed` /
`independence=constructed`; `mve2_run.py` reports:

- `formal_eligible = 0`;
- `formal.records = 0`;
- `constructed.records = 1`.

This is checked end to end in `reproduce_precollection.sh`.

## 2. Live acquisition wiring

`tools/capture_precollection.py` has three modes:

| Mode | Behaviour |
|---|---|
| `plan` | prints the exact gateway/read-only/camera wiring and the signals still missing; no hardware touched |
| `replay` | consumes the recorded manifest and writes a live-shaped capture bundle for offline acceptance |
| `live` | operator-side execution; requires `--operator-authorized --execute`; not run in this round |

Live mode uses the existing components, not a new device owner or motion path:

| Signal | Existing path | What the tool records |
|---|---|---|
| Open request | `jcheng_system_core.transport.GatewayClient` `validate`/`execute`; `scope=gripper` lease | `command_id`/`episode_id`, lease_id, contract hash, request/accepted/execute monotonic times, responses |
| Gripper feedback | `jcheng_vendor.piper_readonly.PiperReadOnlyBus` + `decode_gripper` (`0x2A8`) | every frame: opening mm, effort, status, `time.monotonic()` receipt |
| Threshold crossing | the same feedback series | last below, first crossing, crossing interval, threshold |
| Top camera | existing `depth_capture.py` (Orbbec) | meta path, frame IDs, `depth_us`/`colour_us`, `host_us`, clock domain, calibration ID; same-trial candidate defaults to `top_capture/color.png` |
| Side camera | existing `side_depth.py --capture` (D435i `v4l2-ctl`) | raw frame IDs, host read times, calibration ID; device time is **missing** |
| Side measurement | existing `side_depth.py` measurement JSON (`--side-measure-json`) | per-frame bottom values, `dy_mm`, `width_mm`, `bottom_sigma_mm` |
| Independent view | a frame not consumed by the candidate | path, SHA-256, calibration ID, blind packet |

The tool starts the two existing capture commands before the open, reads the
`0x2A8` feedback in a receive-only thread, sends the open through the gateway,
and records the release crossing and camera outputs. The live record keeps the
side view on `host_read`; the temporal verdict therefore stays `unknown` until
the side capture path records a device timestamp.

The live command (not executed) is printed by `--mode plan`; it uses
`$JCHENG_ROOT` and the existing gateway/camera paths. The operator must provide
the side measurement JSON and a separate per-session authorization.

## 3. Blind packet and merge

`tools/merge_blind_label.py` verifies:

- the packet/label `episode_id` matches the candidate record;
- every blind frame exists and its SHA-256 matches;
- the packet declares no candidate data, no candidate verdicts and no prior
  label;
- candidate image paths/hashes and blind frame paths/hashes do not overlap;
- the label is in the schema and has reviewer, reviewed_at and
  `independence=independent`.

It then writes the label and an audit block. A record whose side depth is still
host-read remains invalid after the merge; the merge does not fabricate a
timestamp.

Offline acceptance used `blind_labels_completed_fixture.json` (label `seated`,
reviewer marked "offline fixture"). The merge reports:

- candidate top image `seated_top.png` hash `dc30e9ad…`;
- blind side frame `side.png` hash `50199483…`;
- path/hash overlap: none;
- merged record: `ground_truth.label=seated`, `independence=independent`;
- `mve2_run` still reports `side_time_source_not_captured` / T unknown /
  `formal_eligible=0` because the side device timestamp is still missing.

## 4. Offline acceptance output

`JCHENG_ROOT=/path/to/jcheng-robotics bash reproduce_precollection.sh` prints:

```text
PASS complete=valid/T-success; missing-clock=clock_domain_mismatch/T-unknown;
side-host-read=side_time_source_not_captured/T-unknown;
fixture-lock requested real/independent -> constructed/formal=0;
capture-replay side-host-read -> T-unknown/formal=0;
blind label merged with frame/hash separation;
blind packet=no candidate data/blank labels
```

The acceptance covers:

1. the complete constructed record: valid, B/S/T success;
2. the missing-clock record: `clock_domain_mismatch`, T unknown;
3. the side host-read record: `side_time_source_not_captured`, T unknown;
4. the fixture-lock variant: real/independent requested but constructed/formal 0;
5. the capture replay record: live-shaped side host-read, T unknown/formal 0;
6. the blind merge: same episode, hashes verified, no candidate/blind overlap,
   label applied, still T unknown/formal 0.

## 5. First real record: rerun command

The live command is the one printed by `--mode plan`. The full form:

```bash
python3 tools/capture_precollection.py --mode live \
  --root $JCHENG_ROOT \
  --episode-id piper-real-001 \
  --command-id piper-real-001-open \
  --interface can_follower1 \
  --gateway-url http://127.0.0.1:8768 \
  --token-file /path/to/gateway-token \
  --contract-yaml /path/to/jcheng-system/configs/contract.yaml \
  --system-pythonpath /path/to/jcheng-system/ros2_ws/src/jcheng_system_core \
  --readonly-pythonpath /path/to/jcheng-vendor/jcheng_vendor \
  --top-capture-command 'python3 depth_capture.py --frames 10 --out {out}' \
  --side-capture-command 'python3 side_depth.py --capture --frames 4 --out {out}' \
  --side-measure-json /path/to/side_measure.json \
  --independent-frame /path/to/independent_side.png \
  --operator-authorized --execute
```

The candidate top frame defaults to the same-trial `top_capture/color.png`;
pass `--candidate-image` only to override it with a verified same-trial frame.
The live mode now rejects missing required paths before it touches the gateway,
the bus or either camera.

After capture:

```bash
python3 tools/merge_blind_label.py \
  --root $JCHENG_ROOT \
  --record <capture_out>/episode_capture.jsonl \
  --packet <capture_out>/blind_packet.json \
  --labels <completed_blind_labels.json> \
  --out <capture_out>/episode_labeled.jsonl

python3 tools/mve2_run.py \
  --input <capture_out>/episode_labeled.jsonl \
  --out-dir <capture_out>/run_labeled
```

## 6. What is still missing

The open request receipt time and the per-frame gripper series are now wired,
but they have not been exercised on hardware. The actual signals still missing
for a formal verdict are:

1. **Side D435i device capture time.** `side_depth.py` writes raw frames only;
   the live record keeps the side view on `host_read`, so T stays unknown.
2. **Side frame ID to depth value mapping.** The existing measurement JSON has
   per-frame bottom values but no captured timestamp per raw frame.
3. **Top device-to-host boot anchor.** The top meta has device and host read
   times; the live record uses host read times and does not claim a device
   epoch conversion.
4. **Blind reviewer label.** The packet is a blank template; the completed
   fixture in the acceptance is not a real annotation.
5. **Release threshold.** 90 mm is assumed; pin it from the gripper/tray
   geometry.
6. **Operator authorization.** The live command needs a separate, explicit,
   per-session authorization.

## 7. Artefact hashes

| Artefact | SHA-256 |
|---|---|
| `manifest.json` | `a7f903a7…` |
| `manifest_real_variant.json` | see `reproduce_precollection.sh` |
| `capture_plan.md` | `01afd225…` |
| `capture_replay/episode_capture.jsonl` | `ab76a97a…` |
| `capture_replay/episode_labeled.jsonl` | `ad0af984…` |
| `capture_replay/capture_session.json` | `09421ef2…` |
| `capture_replay/blind_packet.json` | `e14960ec…` |
| `capture_replay/run/import_report.json` | `c0aaf8ba…` |
| `capture_replay/run_labeled/import_report.json` | `a758f6c7…` |

## 8. Verdict

The acquisition tooling is ready: the constructed export is fixture-locked, the
live wiring uses the existing gateway/read-only/camera ownership, the capture
replay produces the live record shape, and the blind packet merge verifies
frame provenance and hashes. No hardware session was run. The first real record
will still be rejected by the temporal gate until the side D435i device
timestamp (and the other fields above) exist; that is the current actual
signal gap, not a classifier failure.
