#!/usr/bin/env python3
"""PiPER pre-collection acquisition orchestrator.

Three modes:

* ``plan``   — print the exact live wiring: gateway open command and IDs, the
  read-only ``0x2A8`` interface, the existing top/side capture commands, the
  signals that will be recorded, and the signals that are still missing. It
  does not touch hardware.
* ``replay`` — read the recorded/constructed manifest and produce a
  capture-session bundle plus a live-shaped MVE-2 record (side depth host-read
  only, ground truth pending). This is the offline acceptance input.
* ``live``   — the operator-side wiring. It uses the existing gateway
  ``GatewayClient`` (leases/validate/execute), the read-only
  ``PiperReadOnlyBus`` (no send path), and invokes the existing top
  ``depth_capture.py`` and side ``side_depth.py`` capture entries. It refuses to
  run without ``--operator-authorized`` and ``--execute``.

The live mode does not add a second camera owner, a second motion path or a new
DDS participant. It records the open request acceptance time, every ``0x2A8``
feedback frame with its monotonic receipt time, the threshold crossing, the
camera frame IDs/times/clock domains/calibration IDs, and the conversion
evidence. The side D435i capture still writes raw frames only; the live record
therefore keeps the side view on ``host_read`` and the temporal verdict stays
unknown until that path records a device timestamp.

Usage:
    python3 tools/capture_precollection.py --mode plan \
        --root /path/to/jcheng-robotics \
        --manifest data/mve2_precollection/manifest.json
    python3 tools/capture_precollection.py --mode replay \
        --root /path/to/jcheng-robotics \
        --manifest data/mve2_precollection/manifest.json \
        --out-dir data/mve2_precollection/capture_replay
    # live (not run; needs separate authorization):
    python3 tools/capture_precollection.py --mode live \
        --operator-authorized --execute ...
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
TOOLS = HERE.parent
EXPERIMENT = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import export_precollection as export  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(
        timezone.utc
    )


def plan_text(manifest: dict[str, Any], root: Path) -> str:
    top = manifest["top_capture"]
    side = manifest["side_capture"]
    independent = manifest["independent"]["frames"][0]["path"]
    return "\n".join(
        [
            "# PiPER pre-collection live wiring plan",
            "",
            "**Plan only. No hardware is touched by this mode.**",
            "",
            "| Item | Value |",
            "|---|---|",
            f"| Episode ID | `{manifest['episode_id']}` |",
            f"| Command ID | `{manifest['episode_id']}-open` |",
            f"| Gateway | `{manifest.get('gateway_url', 'http://127.0.0.1:8768')}` |",
            f"| Lease scope | `gripper` |",
            f"| Open command | `GRIPPER` target `{manifest.get('open_rad', 0.0995)}` m |",
            f"| Release threshold | `{manifest['release_threshold_m']}` m (assumed; pin on site) |",
            f"| Feedback | `0x2A8` read-only, interface `{manifest.get('interface', 'can_follower1')}`, `gripper_at` monotonic |",
            f"| Top capture | `{top.get('capture_command', 'depth_capture.py --frames 10')}` |",
            f"| Side capture | `{side.get('capture_command', 'side_depth.py --capture --frames 4')}` |",
            f"| Top calibration | `{top['calibration_id']}` |",
            f"| Side calibration | `{side['calibration_id']}` |",
            f"| Independent frame | `{independent}` |",
            "",
            "## Recorded live signals",
            "",
            "- open request start and gateway acceptance times, command_id/episode_id, lease_id, contract hash",
            "- every 0x2A8 frame: opening mm, effort, status, monotonic receipt time",
            "- last below and first crossing of the release threshold, crossing interval",
            "- top frame IDs, depth_us/colour_us, host_us, clock domain, calibration ID",
            "- candidate top frame: same-trial `top_capture/color.png` (override with `--candidate-image`)",
            "- side raw frame IDs, host read times, calibration ID (device time missing)",
            "- independent frame path and SHA-256",
            "",
            "## Still missing before a formal verdict",
            "",
            "- side D435i device capture time (the v4l2-ctl path writes raw frames only)",
            "- side frame ID to depth value mapping",
            "- top device-to-host boot anchor (host read times are recorded, not a sensor epoch)",
            "- blind annotator label and reviewer",
            "- release threshold pinned from the gripper/tray geometry",
            "- separate per-session operator authorization",
            "",
            "## Live command (not executed)",
            "",
            "```bash",
            f"python3 tools/capture_precollection.py --mode live \\",
            "  --root $JCHENG_ROOT \\",
            f"  --episode-id {manifest['episode_id']} \\",
            f"  --command-id {manifest['episode_id']}-open \\",
            f"  --interface can_follower1 \\",
            f"  --gateway-url http://127.0.0.1:8768 \\",
            f"  --token-file /path/to/gateway-token \\",
            f"  --contract-yaml /path/to/jcheng-system/configs/contract.yaml \\",
            f"  --system-pythonpath /path/to/jcheng-system/ros2_ws/src/jcheng_system_core \\",
            f"  --readonly-pythonpath /path/to/jcheng-vendor/jcheng_vendor \\",
            f"  --top-capture-command 'python3 depth_capture.py --frames 10 --out {{out}}' \\",
            f"  --side-capture-command 'python3 side_depth.py --capture --frames 4 --out {{out}}' \\",
            f"  --side-measure-json /path/to/side_measure.json \\",
            f"  --independent-frame {independent} \\",
            f"  --operator-authorized --execute",
            "```",
        ]
    ) + "\n"


def side_host_read_frames(
    side: dict[str, Any], host_read: datetime
) -> list[dict[str, Any]]:
    frames = []
    for index, depth_mm in enumerate(side["per_frame_depth_mm"]):
        stamp = host_read + timedelta(milliseconds=index * 33.0)
        frames.append(
            {
                "t": iso(stamp),
                "frame_id": f"side_host_read_{index:03d}",
                "depth_mm": float(depth_mm),
                "host_read_time": iso(stamp),
                "device_time": None,
            }
        )
    return frames


def build_capture_record(
    manifest: dict[str, Any],
    top: list[dict[str, Any]],
    independent: list[dict[str, Any]],
    open_event: dict[str, Any],
    crossing_result: dict[str, Any],
    side_frames: list[dict[str, Any]],
    release_host: datetime,
    command_id: str,
    capture_origin: str,
) -> dict[str, Any]:
    side = manifest["side_capture"]
    candidate = {
        "bottom_mm": float(side["bottom_mm"]),
        "dy_mm": float(side["dy_mm"]),
        "dx_mm": 0.0,
        "width_mm": float(side["width_mm"]),
        "bottom_sigma_mm": float(side["bottom_sigma_mm"]),
        "bottom_values_mm": [float(value) for value in side["per_frame_depth_mm"]],
        "expected_depth_m": 0.00446,
        "tolerance_m": 0.002,
        "object_present": True,
        "target_visible": True,
        "scene_shift": False,
        "mask_fragmented": False,
        "object_target_association": "outside_target",
        "timestamp_class": "derived",
    }
    ground_truth = {
        "label": "unknown",
        "source": "blind_packet_pending",
        "confidence": "unknown",
        "independence": "none",
        "reviewer": None,
        "note": "Live record: the blind packet is blank until the annotator returns a label.",
    }
    top_frame = top[-1]
    return {
        "episode_id": manifest["episode_id"],
        "session_id": manifest["session_id"],
        "attempt_id": manifest["attempt_id"],
        "source": "pre_collection",
        "trial_class": "real",
        "command_id": command_id,
        "time_source": "sensor_capture",
        "clock_domain": "host_epoch",
        "t_release": iso(release_host),
        "command_outcome": "COMPLETED",
        "gripper_width_m": float(side.get("open_mm", 99.2)) / 1000.0,
        "views": {
            "side_depth": {
                "source": side["source"],
                "calibration_id": side["calibration_id"],
                "clock_domain": "host_epoch",
                "time_source": "host_read",
                "frames": side_frames,
            },
            "top": {
                "source": "gemini_335l_top_colour",
                "calibration_id": manifest["top_capture"]["calibration_id"],
                "clock_domain": "host_epoch",
                "time_source": "host_read",
                "frames": [
                    {
                        "t": iso(
                            parse_iso(top_frame["host_read_time"])
                        ),
                        "frame_id": top_frame["frame_id"],
                        "path": manifest["top_capture"]["candidate_image"],
                    }
                ],
                "association": "outside_target",
            },
            "independent": {
                "source": "blind_packet_template",
                "calibration_id": independent[0]["calibration_id"],
                "clock_domain": "host_epoch",
                "time_source": "derived",
                "role": "ground_truth_only",
                "frames": independent,
            },
        },
        "candidate_features": candidate,
        "ground_truth": ground_truth,
        "precollection": {
            "capture_origin": capture_origin,
            "device_owner": "existing top depth_capture.py / side side_depth.py",
            "open_event": open_event,
            "gripper_crossing": crossing_result,
            "top_frames": top,
            "side_capture": side,
            "side_frames": side_frames,
            "blind_label_pending": True,
            "missing_signals": [
                "side_capture.device_time",
                "side_capture.per_frame_timestamp",
                "side_capture.frame_id_to_depth_value",
                "top_capture.device_to_host_boot_anchor",
                "independent.reviewer_label",
                "release_threshold_pin",
                "operator_authorization_for_real_session",
            ],
        },
        "note": (
            "Live-shaped pre-collection record: side depth is host-read only and "
            "the blind label is pending, so the temporal verdict must be unknown "
            "until the side device timestamp and the independent label exist."
        ),
    }


def blind_bundle(
    manifest: dict[str, Any],
    independent: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], str]:
    labels = {
        "episode_id": manifest["episode_id"],
        "label": None,
        "label_schema_version": "mve2-physical-label-v1",
        "reviewer": None,
        "reviewed_at": None,
        "independence": "independent",
        "notes": "",
    }
    packet = {
        "episode_id": manifest["episode_id"],
        "session_id": manifest["session_id"],
        "attempt_id": manifest["attempt_id"],
        "packet_status": "template_pending_real_frames",
        "candidate_data_included": False,
        "candidate_verdicts_included": False,
        "ground_truth_included": False,
        "frames": independent,
        "calibration_ids": sorted(
            {frame["calibration_id"] for frame in independent}
        ),
        "label_schema": [
            {"value": "seated", "definition": "tray fully down in the target slot"},
            {"value": "rim_blocked", "definition": "tray resting on the rim, not down"},
            {"value": "lateral_offset", "definition": "tray at seating height but laterally offset"},
            {"value": "wrong_slot", "definition": "tray outside or in a different slot"},
            {"value": "rebound", "definition": "tray appears seated at release and moves out within 2 s"},
            {"value": "unknown", "definition": "occluded, stale, conflicting or insufficient evidence"},
        ],
        "labels_template_path": "blind_labels_template.json",
        "instructions": [
            "Use only the frames listed here; do not open candidate features, candidate verdicts or prior labels.",
            "Label the tray state after the release, not the command outcome.",
            "If the tray is occluded, the timestamps are unusable or the views disagree, choose unknown and note why.",
            "Return the completed blind_labels_template.json with reviewer and reviewed_at filled.",
        ],
    }
    lines = [
        "# MVE-2 blind observation packet",
        "",
        f"Episode: `{manifest['episode_id']}` · status: **template pending real frames**",
        "",
        "This packet contains independent observation frames only. It does not "
        "contain candidate features, candidate verdicts, or a prior ground-truth label.",
        "",
        "| Frame | Path | SHA-256 | Calibration | Time source |",
        "|---|---|---|---|---|",
    ]
    for frame in independent:
        lines.append(
            f"| {frame['frame_id']} | `{frame['path']}` | `{frame['sha256']}` | "
            f"`{frame['calibration_id']}` | file mtime |"
        )
    lines.extend(
        [
            "",
            "The blank label form is `blind_labels_template.json`.",
        ]
    )
    return packet, labels, "\n".join(lines) + "\n"


def replay_bundle(
    manifest: dict[str, Any], root: Path, out: Path
) -> dict[str, Any]:
    meta_path = export.resolve(EXPERIMENT, manifest["top_capture"]["meta"])
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    top = export.top_frames(manifest, meta, root)
    independent, independent_hashes = export.independent_frames(manifest, root)
    open_event = export.find_open_event(
        export.resolve(root, manifest["open_event"]["path"]),
        manifest["open_event"]["kind"],
        float(manifest["open_event"]["target"]),
    )
    open_event["event_path"] = manifest["open_event"]["path"]
    crossing_result = export.crossing(
        [float(value) for value in manifest["gripper_series"]["values_mm"]],
        [float(value) for value in manifest["gripper_series"]["times_monotonic_s"]],
        float(manifest["release_threshold_m"]),
    )
    crossing_result["clock"] = manifest["gripper_series"]["clock"]
    crossing_result["timestamp_source"] = manifest["gripper_series"]["timestamp_source"]
    host_read = export.parse_iso(manifest["side_capture"]["host_read_time"])
    side_frames = side_host_read_frames(manifest["side_capture"], host_read)
    release_host = host_read - timedelta(milliseconds=50.0)
    record = build_capture_record(
        manifest,
        top,
        independent,
        open_event,
        crossing_result,
        side_frames,
        release_host,
        f"{manifest['episode_id']}-open",
        "capture_replay_fixture",
    )
    packet, labels, packet_md = blind_bundle(manifest, independent)
    session = {
        "episode_id": manifest["episode_id"],
        "command_id": f"{manifest['episode_id']}-open",
        "mode": "replay",
        "open_request": open_event,
        "gripper_series": crossing_result,
        "top_capture": {"meta": manifest["top_capture"]["meta"], "frames": top},
        "side_capture": {
            "source": manifest["side_capture"]["source"],
            "calibration_id": manifest["side_capture"]["calibration_id"],
            "device_time": None,
            "host_read_time": manifest["side_capture"]["host_read_time"],
            "frames": side_frames,
            "timestamp_source": "host_read",
        },
        "independent": independent,
        "blind_packet": "blind_packet.json",
        "missing_signals": record["precollection"]["missing_signals"],
        "source_hashes": {
            "manifest": sha256(
                Path(__file__).resolve().parents[1]
                / "data"
                / "mve2_precollection"
                / "manifest.json"
            ),
            "capture_meta": sha256(meta_path),
            "open_event": sha256(
                export.resolve(root, manifest["open_event"]["path"])
            ),
            **independent_hashes,
        },
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "episode_capture.jsonl").write_text(
        json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out / "blind_packet.json").write_text(
        json.dumps(packet, indent=1) + "\n", encoding="utf-8"
    )
    (out / "blind_labels_template.json").write_text(
        json.dumps(labels, indent=1) + "\n", encoding="utf-8"
    )
    (out / "blind_packet.md").write_text(packet_md, encoding="utf-8")
    (out / "capture_session.json").write_text(
        json.dumps(session, indent=1) + "\n", encoding="utf-8"
    )
    (out / "capture_session.md").write_text(
        "\n".join(
            [
                "# Capture session (replay fixture)",
                "",
                f"Episode: `{manifest['episode_id']}` · command: `{manifest['episode_id']}-open`",
                "",
                "The record is live-shaped: side depth is host-read only and the "
                "blind label is pending. Expected importer reason: "
                "`side_time_source_not_captured`; temporal verdict unknown.",
                "",
                "Missing signals:",
                *[f"- {item}" for item in record["precollection"]["missing_signals"]],
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return {
        "episode_id": manifest["episode_id"],
        "record": record,
        "packet": packet,
        "labels": labels,
        "session": session,
    }


def live_bundle(args: argparse.Namespace) -> dict[str, Any]:
    """Operator-side live wiring. Not executed by the offline acceptance."""
    if not (args.operator_authorized and args.execute):
        raise SystemExit(
            "live mode requires --operator-authorized and --execute; "
            "no hardware was touched"
        )
    required = (
        ("--episode-id", args.episode_id),
        ("--token-file", args.token_file),
        ("--contract-yaml", args.contract_yaml),
        ("--system-pythonpath", args.system_pythonpath),
        ("--readonly-pythonpath", args.readonly_pythonpath),
        ("--top-capture-command", args.top_capture_command),
        ("--side-capture-command", args.side_capture_command),
        ("--side-measure-json", args.side_measure_json),
        ("--independent-frame", args.independent_frame),
    )
    missing = [flag for flag, value in required if not value]
    if missing:
        raise SystemExit(
            "live mode missing required arguments: "
            + ", ".join(missing)
            + "; no hardware was touched"
        )
    for flag, value in (
        ("--token-file", args.token_file),
        ("--contract-yaml", args.contract_yaml),
        ("--side-measure-json", args.side_measure_json),
        ("--independent-frame", args.independent_frame),
    ):
        if not Path(value).exists():
            raise SystemExit(
                f"{flag} does not exist: {value}; no hardware was touched"
            )
    if args.candidate_image and not Path(args.candidate_image).exists():
        raise SystemExit(
            f"--candidate-image does not exist: {args.candidate_image}; "
            "no hardware was touched"
        )
    for path in (args.system_pythonpath, args.readonly_pythonpath):
        sys.path.insert(0, path)
    from jcheng_system_core.transport import GatewayClient  # type: ignore
    from jcheng_system_core.models import ContractVersion, MotionCommand  # type: ignore
    from jcheng_vendor.piper_readonly import (  # type: ignore
        CAN_ID_GRIPPER,
        PiperReadOnlyBus,
        decode_gripper,
    )

    episode_id = args.episode_id
    command_id = args.command_id or f"{episode_id}-open"
    token = Path(args.token_file).read_text(encoding="utf-8").strip()
    client = GatewayClient(args.gateway_url, token, timeout_s=args.timeout)
    safety = client.safety()
    if not safety.get("armed"):
        raise SystemExit("gateway is not armed; arm it with the operator before capture")
    contract_data = client.checked_contract(Path(args.contract_yaml))
    contract = ContractVersion.from_dict(contract_data["contract"])
    lease = client.acquire_lease(
        args.holder,
        contract,
        scope="gripper",
        ttl_ms=args.lease_ttl_ms,
        deadman_required=True,
    )
    command = MotionCommand.from_dict(
        {
            "intent_id": command_id,
            "idempotency_key": command_id,
            "lease_id": lease["lease_id"],
            "holder": args.holder,
            "source": "precollection-capture",
            "kind": "GRIPPER",
            "profile": "gripper",
            "contract": contract.to_dict(),
            "verify_bus": True,
            "require_measured_state": True,
            "gripper": {
                "position_rad": args.open_rad,
                "max_velocity_rad_s": 0.05,
                "duration_s": 1.0,
                "verify_bus": True,
            },
        }
    )

    top_out = args.out_dir / "top_capture"
    side_out = args.out_dir / "side_capture"
    capture_start_epoch = time.time()
    capture_start_monotonic = time.monotonic()
    top_proc = subprocess.Popen(
        shlex.split(args.top_capture_command.format(out=str(top_out))),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    side_proc = subprocess.Popen(
        shlex.split(args.side_capture_command.format(out=str(side_out))),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    series: list[dict[str, Any]] = []
    stop = threading.Event()
    bus = PiperReadOnlyBus(args.interface)

    def reader() -> None:
        while not stop.is_set():
            for can_id, data in bus.receive(timeout=0.02):
                if can_id != CAN_ID_GRIPPER:
                    continue
                gripper = decode_gripper(data)
                series.append(
                    {
                        "t_monotonic_s": time.monotonic(),
                        "opening_mm": gripper.angle_deg,
                        "effort": gripper.effort,
                        "status_code": gripper.status_code,
                        "episode_id": episode_id,
                        "command_id": command_id,
                    }
                )

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    try:
        time.sleep(max(0.0, args.camera_pre_roll_s))
        request_started = time.monotonic()
        validated = client.validate(command)
        accepted = time.monotonic()
        execute_started = time.monotonic()
        executed = client.execute(command)
        execute_returned = time.monotonic()
        top_output, _ = top_proc.communicate(timeout=args.capture_timeout_s)
        side_output, _ = side_proc.communicate(timeout=args.capture_timeout_s)
        candidate_image = (
            Path(args.candidate_image)
            if args.candidate_image
            else top_out / "color.png"
        )
        if not candidate_image.exists():
            raise SystemExit(f"candidate top frame missing: {candidate_image}")
    finally:
        stop.set()
        thread.join(timeout=2.0)
        bus.close()
        client.release_lease(lease["lease_id"], args.holder)

    open_event = {
        "event_path": "live gateway",
        "kind": "GRIPPER",
        "target_m": args.open_rad,
        "outcome": "COMPLETED",
        "message": "open accepted and executed",
        "feedback_mm": series[-1]["opening_mm"] if series else None,
        "raw_receipt_time": None,
        "receipt_clock": "host_monotonic",
        "timestamp_source": "recorded",
        "command_id": command_id,
        "episode_id": episode_id,
        "lease_id": lease["lease_id"],
        "contract_hash": contract_data["contract"].get("hash"),
        "request_started_monotonic_s": request_started,
        "accepted_monotonic_s": accepted,
        "execute_started_monotonic_s": execute_started,
        "execute_returned_monotonic_s": execute_returned,
        "validate_response": validated,
        "execute_response": executed,
    }
    crossing_result = {
        "threshold_m": args.release_threshold_m,
        "threshold_mm": args.release_threshold_m * 1000.0,
        "clock": "host_monotonic",
        "timestamp_source": "recorded",
    }
    values = [float(frame["opening_mm"]) for frame in series]
    times = [float(frame["t_monotonic_s"]) for frame in series]
    if values and times:
        crossing_result.update(
            export.crossing(values, times, args.release_threshold_m)
        )
    top_meta = json.loads((top_out / "meta.json").read_text(encoding="utf-8"))
    top = []
    epoch = parse_iso(args.device_epoch)
    for index, stamp in enumerate(top_meta["timestamps"]):
        device_us = int(stamp["depth_us"])
        host_us = int(stamp["host_us"])
        top.append(
            {
                "frame_id": f"frame_{index:03d}",
                "device_us": device_us,
                "host_us": host_us,
                "colour_us": int(stamp.get("colour_us", device_us)),
                "device_time": iso(epoch + timedelta(microseconds=device_us)),
                "host_read_time": iso(
                    datetime.fromtimestamp(host_us / 1e6, tz=timezone.utc)
                ),
                "depth_mm": None,
            }
        )
    side_frames = []
    for path in sorted(side_out.glob("depth_*.raw")):
        stat = path.stat()
        side_frames.append(
            {
                "t": iso(datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)),
                "frame_id": path.stem,
                "depth_mm": None,
                "host_read_time": iso(
                    datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                ),
                "device_time": None,
            }
        )
    independent = [
        {
            "frame_id": "blind_side_000",
            "path": args.independent_frame,
            "sha256": sha256(Path(args.independent_frame)),
            "calibration_id": args.independent_calibration_id,
            "mtime": iso(
                datetime.fromtimestamp(
                    Path(args.independent_frame).stat().st_mtime,
                    tz=timezone.utc,
                )
            ),
        }
    ]
    if not args.side_measure_json:
        raise SystemExit(
            "live mode needs --side-measure-json from the existing side_depth "
            "measurement; no hardware was touched"
        )
    measure = json.loads(Path(args.side_measure_json).read_text())
    measure_series = measure.get("series") or []
    if len(measure_series) != len(side_frames):
        raise SystemExit(
            "side measurement series count does not match the captured frames"
        )
    for frame, item in zip(side_frames, measure_series):
        frame["depth_mm"] = float(item["bottom_mm"])
    side_values = [float(item["bottom_mm"]) for item in measure_series]
    side_bottom = float(measure["bottom_mm"])
    side_dy = float(measure["dy_mm"])
    side_width = float(measure["width_mm"])
    side_sigma = float(measure.get("bottom_sigma_mm", 0.0))
    manifest = {
        "episode_id": episode_id,
        "session_id": args.session_id,
        "attempt_id": episode_id,
        "source": "pre_collection",
        "trial_class": "real",
        "release_threshold_m": args.release_threshold_m,
        "top_capture": {
            "meta": str(top_out / "meta.json"),
            "source": "gemini_335l_top",
            "serial": top_meta.get("serial"),
            "calibration_id": args.top_calibration_id,
            "candidate_image": str(candidate_image),
            "device_epoch": args.device_epoch,
            "release_offset_from_first_frame_s": 0.0,
            "association": "outside_target",
        },
        "gripper_series": {
            "clock": "host_monotonic",
            "timestamp_source": "recorded",
            "values_mm": values,
            "times_monotonic_s": times,
        },
        "side_capture": {
            "source": "d435i_side_v4l2",
            "calibration_id": args.side_calibration_id,
            "recorded_measure": args.side_measure_json,
            "per_frame_depth_mm": side_values,
            "bottom_mm": side_bottom,
            "dy_mm": side_dy,
            "width_mm": side_width,
            "bottom_sigma_mm": side_sigma,
            "device_time": None,
            "host_read_time": side_frames[0]["host_read_time"] if side_frames else None,
            "timestamp_source": "host_read",
        },
        "independent": {"frames": independent},
        "ground_truth": {
            "label": "unknown",
            "source": "blind_packet_pending",
            "independence": "none",
            "reviewer": None,
        },
    }
    release_host = datetime.fromtimestamp(
        capture_start_epoch
        + (
            (crossing_result.get("first_crossing") or {}).get("time_s", 0.0)
            - capture_start_monotonic
        ),
        tz=timezone.utc,
    )
    record = build_capture_record(
        manifest,
        top,
        independent,
        open_event,
        crossing_result,
        side_frames,
        release_host,
        command_id,
        "live_gateway",
    )
    packet, labels, packet_md = blind_bundle(manifest, independent)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "episode_capture.jsonl").write_text(
        json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.out_dir / "blind_packet.json").write_text(
        json.dumps(packet, indent=1) + "\n", encoding="utf-8"
    )
    (args.out_dir / "blind_labels_template.json").write_text(
        json.dumps(labels, indent=1) + "\n", encoding="utf-8"
    )
    (args.out_dir / "blind_packet.md").write_text(packet_md, encoding="utf-8")
    session = {
        "episode_id": episode_id,
        "command_id": command_id,
        "mode": "live",
        "open_request": open_event,
        "gripper_series": crossing_result,
        "top_capture": {"meta": str(top_out / "meta.json"), "frames": top},
        "side_capture": {"frames": side_frames, "device_time": None},
        "independent": independent,
        "missing_signals": record["precollection"]["missing_signals"],
        "top_stdout_tail": (top_output or "")[-1000:],
        "side_stdout_tail": (side_output or "")[-1000:],
    }
    (args.out_dir / "capture_session.json").write_text(
        json.dumps(session, indent=1) + "\n", encoding="utf-8"
    )
    return {"record": record, "packet": packet, "session": session}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("plan", "replay", "live"), required=True)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(os.environ.get("JCHENG_ROOT", str(Path(__file__).resolve().parents[5]))),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "data"
        / "mve2_precollection"
        / "manifest.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "data"
        / "mve2_precollection"
        / "capture_replay",
    )
    parser.add_argument("--episode-id")
    parser.add_argument("--session-id", default="piper-precol-live")
    parser.add_argument("--command-id")
    parser.add_argument("--interface", default="can_follower1")
    parser.add_argument("--gateway-url", default="http://127.0.0.1:8768")
    parser.add_argument("--token-file")
    parser.add_argument("--contract-yaml")
    parser.add_argument("--holder", default="precollection-operator")
    parser.add_argument("--system-pythonpath")
    parser.add_argument("--readonly-pythonpath")
    parser.add_argument("--top-capture-command")
    parser.add_argument("--side-capture-command")
    parser.add_argument("--side-measure-json")
    parser.add_argument("--candidate-image")
    parser.add_argument("--independent-frame")
    parser.add_argument("--independent-calibration-id", default="side_ref_20261205")
    parser.add_argument("--top-calibration-id", default="calib_cell_to_top_20261130")
    parser.add_argument("--side-calibration-id", default="side_ref_20261205")
    parser.add_argument("--device-epoch", default="2026-12-01T00:00:00Z")
    parser.add_argument("--open-rad", type=float, default=0.0995)
    parser.add_argument("--release-threshold-m", type=float, default=0.09)
    parser.add_argument("--lease-ttl-ms", type=int, default=30000)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--camera-pre-roll-s", type=float, default=0.2)
    parser.add_argument("--capture-timeout-s", type=float, default=60.0)
    parser.add_argument("--operator-authorized", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()

    if args.mode == "plan":
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        sys.stdout.write(plan_text(manifest, root))
        return 0
    if args.mode == "replay":
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        replay_bundle(manifest, root, args.out_dir)
        print(f"wrote capture replay bundle to {args.out_dir}")
        return 0
    live_bundle(args)
    print(f"wrote live capture bundle to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
