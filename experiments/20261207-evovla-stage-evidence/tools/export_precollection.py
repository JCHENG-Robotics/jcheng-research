#!/usr/bin/env python3
"""Export the PiPER pre-collection attempt into the MVE-2 import contract.

Reads the pre-collection manifest, the recorded gateway GRIPPER event, the
recorded Orbbec capture meta, the recorded side-depth post series and the
recorded reference frames. It writes:

* `episode_complete.jsonl` — one constructed MVE-2 record with the top camera
  device clock as the release clock;
* `episode_missing_clock.jsonl` — the same data with the side view declared on
  `host_epoch` and no clock conversion (expected importer reason:
  `clock_domain_mismatch`);
* `episode_side_host_read.jsonl` — the recorded D435i side post series with a
  host-read timestamp only (expected importer reason:
  `side_time_source_not_captured`);
* `blind_packet.json` / `.md` and `blind_labels_template.json` — an
  independent observation packet for a blind annotator; no candidate features,
  candidate verdicts or prior labels;
* `export_report.json` / `.md` — the open request, the gripper feedback
  crossing, the camera source inventory, the missing fields and the expected
  importer reasons.

The export is read-only against the recorded artifacts. The complete and
missing-clock records are constructed fixtures, not physical trials. No robot,
camera, DDS, serial or motion is used.

Usage:
    python3 tools/export_precollection.py \
        --root /path/to/jcheng-robotics \
        --manifest data/mve2_precollection/manifest.json \
        --out-dir data/mve2_precollection/export
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

FEEDBACK_RE = re.compile(r"feedback angle\s+([0-9]+(?:\.[0-9]+)?)")
EXPERIMENT = Path(__file__).resolve().parents[1]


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


def resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def find_open_event(
    path: Path, kind: str, target: float
) -> dict[str, Any]:
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        event = json.loads(line)
        if event.get("kind") != kind:
            continue
        event_target = event.get("target")
        if event_target is None or abs(float(event_target) - float(target)) > 1e-6:
            continue
        feedback = FEEDBACK_RE.search(str(event.get("message") or ""))
        if feedback is None:
            continue
        raw_receipt = (
            event.get("received_at")
            or event.get("timestamp")
            or event.get("gripper_at")
            or event.get("t")
        )
        return {
            "event_path": str(path),
            "line": number,
            "kind": kind,
            "target_m": float(event_target),
            "outcome": event.get("outcome"),
            "message": event.get("message"),
            "feedback_mm": float(feedback.group(1)),
            "raw_receipt_time": raw_receipt,
            "receipt_clock": event.get("clock")
            or "host_monotonic (piper_readonly.PiperChannelState.gripper_at; not exported)",
            "timestamp_source": "recorded" if raw_receipt else "missing",
        }
    raise SystemExit(
        f"no {kind} event with target {target} and a feedback angle in {path}"
    )


def crossing(
    values_mm: list[float],
    times_s: list[float],
    threshold_m: float,
) -> dict[str, Any]:
    if len(values_mm) != len(times_s):
        raise SystemExit("gripper values and times have different lengths")
    points = sorted(zip(times_s, values_mm))
    threshold_mm = threshold_m * 1000.0
    below = [index for index, (_, value) in enumerate(points) if value < threshold_mm]
    at_or_above = [
        index for index, (_, value) in enumerate(points) if value >= threshold_mm
    ]
    if not below or not at_or_above:
        raise SystemExit("gripper series does not cross the release threshold")
    last_below = below[-1]
    first_crossing = next(
        (index for index in at_or_above if index > last_below), None
    )
    if first_crossing is None:
        raise SystemExit("no crossing after the last below-threshold frame")
    return {
        "threshold_m": threshold_m,
        "threshold_mm": threshold_mm,
        "last_below": {
            "index": last_below,
            "value_mm": points[last_below][1],
            "time_s": points[last_below][0],
        },
        "first_crossing": {
            "index": first_crossing,
            "value_mm": points[first_crossing][1],
            "time_s": points[first_crossing][0],
        },
        "crossing_interval_ms": round(
            (points[first_crossing][0] - points[last_below][0]) * 1000.0, 3
        ),
    }


def top_frames(
    manifest: dict[str, Any], meta: dict[str, Any], root: Path
) -> list[dict[str, Any]]:
    top = manifest["top_capture"]
    indices = [int(index) for index in top["frame_indices"]]
    depths = [float(value) for value in top["per_frame_depth_mm"]]
    if len(indices) != len(depths):
        raise SystemExit("top frame_indices and per_frame_depth_mm differ")
    epoch = parse_iso(top["device_epoch"])
    frames = []
    for position, (index, depth_mm) in enumerate(zip(indices, depths)):
        stamp = meta["timestamps"][index]
        depth_us = int(stamp["depth_us"])
        host_us = int(stamp["host_us"])
        colour_us = int(stamp.get("colour_us", depth_us))
        device_dt = epoch + timedelta(microseconds=depth_us)
        host_dt = datetime.fromtimestamp(host_us / 1e6, tz=timezone.utc)
        frames.append(
            {
                "frame_id": f"frame_{index:03d}",
                "device_us": depth_us,
                "host_us": host_us,
                "colour_us": colour_us,
                "device_time": iso(device_dt),
                "host_read_time": iso(host_dt),
                "depth_mm": depth_mm,
            }
        )
    return frames


def independent_frames(
    manifest: dict[str, Any], root: Path
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    frames = []
    hashes = {}
    for index, value in enumerate(manifest["independent"]["frames"]):
        if not isinstance(value, dict) or "path" not in value:
            raise SystemExit("independent.frames entries must be objects with path")
        path_value = str(value["path"])
        path = resolve(root, path_value)
        if not path.is_file():
            raise SystemExit(f"independent frame missing: {path}")
        digest = sha256(path)
        hashes[path_value] = digest
        stat = path.stat()
        frames.append(
            {
                "frame_id": str(value.get("frame_id") or f"independent_{index:03d}"),
                "path": path_value,
                "sha256": digest,
                "mtime": iso(
                    datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                ),
                "calibration_id": str(value.get("calibration_id") or "unknown"),
            }
        )
    return frames, hashes


def build_complete(
    manifest: dict[str, Any],
    top: list[dict[str, Any]],
    independent: list[dict[str, Any]],
    open_event: dict[str, Any],
    crossing_result: dict[str, Any],
    meta: dict[str, Any],
) -> dict[str, Any]:
    first = top[0]
    release_dt = parse_iso(first["device_time"]) - timedelta(
        seconds=float(manifest["top_capture"]["release_offset_from_first_frame_s"])
    )
    side_frames = [
        {
            "t": frame["device_time"],
            "frame_id": frame["frame_id"],
            "depth_mm": frame["depth_mm"],
            "device_us": frame["device_us"],
            "host_us": frame["host_us"],
        }
        for frame in top
    ]
    top_frame = top[-1]
    candidate = {
        "bottom_mm": 4.46,
        "dy_mm": 0.0,
        "dx_mm": 0.0,
        "width_mm": 128.0,
        "bottom_sigma_mm": 0.05,
        "bottom_values_mm": [frame["depth_mm"] for frame in top],
        "expected_depth_m": 0.00446,
        "tolerance_m": 0.002,
        "object_present": True,
        "target_visible": True,
        "scene_shift": False,
        "mask_fragmented": False,
        "object_target_association": manifest["top_capture"]["association"],
        "timestamp_class": "captured",
    }
    ground_truth = {
        "label": manifest["ground_truth"]["label"],
        "source": "constructed_state_reference",
        "confidence": "high",
        "independence": "constructed",
        "reviewer": "constructed fixture",
        "note": manifest["ground_truth"].get("note", ""),
    }
    fixture_lock = {
        "enabled": True,
        "forced_source": "constructed",
        "forced_trial_class": "constructed",
        "forced_independence": "constructed",
        "requested_source": manifest.get("source"),
        "requested_trial_class": manifest.get("trial_class"),
        "requested_independence": (manifest.get("ground_truth") or {}).get(
            "independence"
        ),
    }
    precollection = {
        "release_clock": "gemini_device_us_epoch",
        "device_epoch": manifest["top_capture"]["device_epoch"],
        "release_time": iso(release_dt),
        "release_offset_from_first_frame_ms": round(
            float(manifest["top_capture"]["release_offset_from_first_frame_s"])
            * 1000.0,
            3,
        ),
        "feedback_clock": manifest["gripper_series"]["clock"],
        "feedback_to_release": {
            "method": "constructed session alignment",
            "evidence": "crossing interval preserved; absolute alignment to the top device clock is constructed",
            "crossing_interval_ms": crossing_result["crossing_interval_ms"],
        },
        "top_device_to_host": {
            "note": "host_us is the host read time; it is recorded as evidence, not claimed as sensor capture time",
            "frames": [
                {
                    "frame_id": frame["frame_id"],
                    "device_us": frame["device_us"],
                    "host_us": frame["host_us"],
                    "device_time": frame["device_time"],
                    "host_read_time": frame.get("host_read_time"),
                }
                for frame in top
            ],
        },
        "open_event": open_event,
        "gripper_crossing": crossing_result,
        "side_capture": manifest["side_capture"],
        "independent_packet": "blind_packet.json",
        "candidate": candidate,
        "constructed": True,
        "fixture_lock": fixture_lock,
    }
    return {
        "episode_id": manifest["episode_id"],
        "session_id": manifest["session_id"],
        "attempt_id": manifest["attempt_id"],
        "source": "constructed",
        "trial_class": "constructed",
        "time_source": "sensor_capture",
        "clock_domain": "gemini_device_us_epoch",
        "t_release": iso(release_dt),
        "command_outcome": "COMPLETED",
        "gripper_width_m": 0.0995,
        "views": {
            "side_depth": {
                "source": "gemini_335l_top_depth",
                "calibration_id": manifest["top_capture"]["calibration_id"],
                "clock_domain": "gemini_device_us_epoch",
                "time_source": "sensor_capture",
                "frames": side_frames,
            },
            "top": {
                "source": "gemini_335l_top_colour",
                "calibration_id": manifest["top_capture"]["calibration_id"],
                "clock_domain": "gemini_device_us_epoch",
                "time_source": "sensor_capture",
                "frames": [
                    {
                        "t": top_frame["device_time"],
                        "frame_id": top_frame["frame_id"],
                        "path": manifest["top_capture"]["candidate_image"],
                    }
                ],
                "association": manifest["top_capture"]["association"],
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
        "precollection": precollection,
        "note": (
            "Constructed pre-collection fixture. Top device times from "
            "capture_meta_1201.json (2026-12-01); side depth values from the "
            "2026-12-06 P03 post series; gripper open 99.2 mm from "
            "gateway_run12_tail.jsonl; intermediate gripper frames/times and "
            "the release alignment are constructed. Not a physical trial."
        ),
    }


def build_missing_clock(complete: dict[str, Any]) -> dict[str, Any]:
    record = copy.deepcopy(complete)
    record["episode_id"] = f"{complete['episode_id']}-missing-clock"
    record["attempt_id"] = f"{complete['attempt_id']}-missing-clock"
    record["views"]["side_depth"]["clock_domain"] = "host_epoch"
    record["views"]["side_depth"].pop("time_conversion", None)
    record["precollection"]["missing_clock_conversion"] = True
    record["note"] = (
        "Missing clock conversion: the side view is declared on host_epoch "
        "while the release is on gemini_device_us_epoch, and no time_conversion "
        "is supplied. Expected importer reason: clock_domain_mismatch; the "
        "temporal verdict must be unknown."
    )
    return record


def build_side_host_read(
    manifest: dict[str, Any], independent: list[dict[str, Any]]
) -> dict[str, Any]:
    side = manifest["side_capture"]
    host_read = parse_iso(side["host_read_time"])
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
    release = host_read - timedelta(milliseconds=100.0)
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
        "label": manifest["side_ground_truth"]["label"],
        "source": manifest["side_ground_truth"]["source"],
        "confidence": "high",
        "independence": manifest["side_ground_truth"]["independence"],
        "reviewer": "G0-R1",
        "note": manifest["side_ground_truth"]["note"],
    }
    return {
        "episode_id": "piper-precol-side-host-read",
        "session_id": manifest["session_id"],
        "attempt_id": "piper-precol-side-host-read",
        "source": "fixture",
        "trial_class": "fixture",
        "time_source": "sensor_capture",
        "clock_domain": "host_epoch",
        "t_release": iso(release),
        "command_outcome": "COMPLETED",
        "gripper_width_m": 0.0995,
        "views": {
            "side_depth": {
                "source": side["source"],
                "calibration_id": side["calibration_id"],
                "clock_domain": "host_epoch",
                "time_source": "host_read",
                "frames": frames,
            },
            "top": {
                "source": "gemini_335l_top_colour",
                "calibration_id": manifest["top_capture"]["calibration_id"],
                "clock_domain": "host_epoch",
                "time_source": "sensor_capture",
                "frames": [
                    {
                        "t": iso(host_read + timedelta(milliseconds=100.0)),
                        "frame_id": "top_host_read_000",
                        "path": "ckw_labpick/system/deploy/piper-cell/evidence/20261201_tray_retry_pick_place/tray_after_place2_crop_1201.png",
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
            "side_capture": side,
            "note": "The D435i v4l2-ctl capture writes raw depth frames only; no device or host timestamp is written. The frame times are host-read times constructed from the recorded file time.",
            "missing": ["side_capture.device_time", "side_capture.per_frame_timestamp", "side_capture.frame_id_to_depth_value"],
        },
        "note": (
            "Source-inventory fixture: the recorded D435i side post series has "
            "host-read time only. Expected importer reason: "
            "side_time_source_not_captured; the temporal verdict must be unknown."
        ),
    }


def blind_packet(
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
        "calibration_ids": sorted({frame["calibration_id"] for frame in independent}),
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
        "contain candidate features, candidate verdicts, or a prior ground-truth "
        "label.",
        "",
        "| Frame | Path | SHA-256 | Calibration | Time source |",
        "|---|---|---|---|---|",
    ]
    for frame in independent:
        lines.append(
            f"| {frame['frame_id']} | `{frame['path']}` | `{frame['sha256']}` | "
            f"`{frame['calibration_id']}` | {frame.get('mtime', 'file mtime')} |"
        )
    lines.extend(
        [
            "",
            "## Label schema",
            "",
            "| Label | Definition |",
            "|---|---|",
        ]
    )
    for item in packet["label_schema"]:
        lines.append(f"| `{item['value']}` | {item['definition']} |")
    lines.extend(
        [
            "",
            "## Instructions",
            "",
            *[f"- {line}" for line in packet["instructions"]],
            "",
            "The blank label form is `blind_labels_template.json`.",
        ]
    )
    return packet, labels, "\n".join(lines) + "\n"


def render_report(report: dict[str, Any]) -> str:
    open_event = report["open_request"]
    series = report["gripper_series"]
    lines = [
        "# MVE-2 pre-collection export report",
        "",
        "**Constructed offline fixture; not a physical trial.**",
        "",
        "## Fixture lock",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Enabled | {report['fixture_lock']['enabled']} |",
        f"| Requested source | {report['fixture_lock']['requested_source']} |",
        f"| Requested trial class | {report['fixture_lock']['requested_trial_class']} |",
        f"| Requested independence | {report['fixture_lock']['requested_independence']} |",
        f"| Forced source | {report['fixture_lock']['forced_source']} |",
        f"| Forced trial class | {report['fixture_lock']['forced_trial_class']} |",
        f"| Forced independence | {report['fixture_lock']['forced_independence']} |",
        "",
        "## Evidence separation",
        "",
        "| Evidence | Path | SHA-256 |",
        "|---|---|---|",
        f"| Candidate image | `{report['evidence_separation']['candidate_image']['path']}` | `{report['evidence_separation']['candidate_image']['sha256']}` |",
        *[
            f"| Blind {frame['frame_id']} | `{frame['path']}` | `{frame['sha256']}` |"
            for frame in report["evidence_separation"]["blind_frames"]
        ],
        f"| Overlap | — | {report['evidence_separation']['overlap'] or 'none'} |",
        f"| Blind flags | — | {report['evidence_separation']['blind_packet_flags']} |",
        "",
        "## Open request",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Event | `{open_event['event_path']}` line {open_event['line']} |",
        f"| Target | {open_event['target_m']} m |",
        f"| Outcome | {open_event['outcome']} |",
        f"| Feedback | {open_event['feedback_mm']} mm |",
        f"| Raw receipt time | {open_event['raw_receipt_time']} |",
        f"| Receipt clock | {open_event['receipt_clock']} |",
        f"| Timestamp source | {open_event['timestamp_source']} |",
        "",
        "## Gripper crossing",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Threshold | {series['threshold_mm']} mm |",
        f"| Last below | {series['last_below']['value_mm']} mm at t={series['last_below']['time_s']} s |",
        f"| First crossing | {series['first_crossing']['value_mm']} mm at t={series['first_crossing']['time_s']} s |",
        f"| Crossing interval | {series['crossing_interval_ms']} ms |",
        f"| Clock | {series['clock']} |",
        f"| Timestamp source | {series['timestamp_source']} |",
        "",
        "## Camera source inventory",
        "",
        "| Source | Device time | Host read time | Calibration | Frame IDs | Per-frame depth | Conversion evidence | Importer expectation |",
        "|---|---|---|---|---|---|---|---|",
        f"| Top (Orbbec) | `depth_us` / `colour_us` | `host_us` | `{report['camera_sources']['top']['calibration_id']}` | `frame_000..frame_003` | constructed seated reference | device and host times recorded; release uses the device clock; host read times are evidence only | valid |",
        f"| Side (D435i) | **none** | file mtime only | `{report['camera_sources']['side']['calibration_id']}` | none written | recorded P03 post series | **none** | `side_time_source_not_captured` |",
        f"| Independent | derived | file mtime | {', '.join(report['camera_sources']['independent']['calibration_ids'])} | blind packet IDs | not consumed | blind packet only | not a candidate input |",
        "",
        "## Records",
        "",
        "| Record | Expected status | Expected reason | Expected temporal |",
        "|---|---|---|---|",
        "| `episode_complete.jsonl` | valid | — | success |",
        "| `episode_missing_clock.jsonl` | invalid | `clock_domain_mismatch` | unknown |",
        "| `episode_side_host_read.jsonl` | invalid | `side_time_source_not_captured` | unknown |",
        "",
        "## Still missing for the first real pre-collection",
        "",
        *[f"- {item}" for item in report["missing_fields"]],
    ]
    return "\n".join(lines) + "\n"


def _self_test() -> None:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mve2_import

    manifest = {
        "episode_id": "fixture-lock-self-test",
        "session_id": "self-test",
        "attempt_id": "self-test",
        "source": "pre_collection",
        "trial_class": "real",
        "top_capture": {
            "calibration_id": "cal",
            "device_epoch": "2026-12-01T00:00:00Z",
            "candidate_image": "x.png",
            "release_offset_from_first_frame_s": 0.2,
            "association": "inside_target",
        },
        "gripper_series": {"clock": "host_monotonic"},
        "side_capture": {
            "source": "side",
            "calibration_id": "side",
            "recorded_measure": "x",
            "per_frame_depth_mm": [4.46],
            "bottom_mm": 4.46,
            "dy_mm": 0.0,
            "width_mm": 128.0,
            "bottom_sigma_mm": 0.05,
            "host_read_time": "2026-12-01T00:00:00Z",
            "timestamp_source": "host_read",
        },
        "independent": {
            "frames": [
                {
                    "path": "side.png",
                    "calibration_id": "side",
                    "frame_id": "blind",
                }
            ]
        },
        "ground_truth": {
            "label": "seated",
            "source": "independent_view",
            "independence": "independent",
            "reviewer": "r",
            "note": "",
        },
    }
    top = [
        {
            "device_time": "2026-12-01T00:00:01.0Z",
            "frame_id": "frame_000",
            "depth_mm": 4.46,
            "device_us": 1_000_000,
            "host_us": 1_000_000,
        }
    ]
    independent = [
        {
            "frame_id": "blind",
            "path": "side.png",
            "sha256": "sha256:x",
            "calibration_id": "side",
            "mtime": "2026-12-01T00:00:00Z",
        }
    ]
    record = build_complete(
        manifest,
        top,
        independent,
        {"kind": "GRIPPER"},
        {"crossing_interval_ms": 50.0},
        {},
    )
    assert record["source"] == "constructed"
    assert record["trial_class"] == "constructed"
    assert record["ground_truth"]["independence"] == "constructed"
    _, row = mve2_import.import_record(record)
    assert row["trial_class"] == "constructed"
    assert row["formal_eligible"] is False
    print("self-test OK")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(os.environ.get("JCHENG_ROOT", str(Path(__file__).resolve().parents[5]))),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "mve2_precollection" / "manifest.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "mve2_precollection" / "export",
    )
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
        return 0
    root = args.root.resolve()
    manifest_path = args.manifest if args.manifest.is_absolute() else root / args.manifest
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    meta_path = resolve(EXPERIMENT, manifest["top_capture"]["meta"])
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    top = top_frames(manifest, meta, root)
    independent, independent_hashes = independent_frames(manifest, root)
    open_event = find_open_event(
        resolve(root, manifest["open_event"]["path"]),
        manifest["open_event"]["kind"],
        float(manifest["open_event"]["target"]),
    )
    open_event["event_path"] = manifest["open_event"]["path"]
    crossing_result = crossing(
        [float(value) for value in manifest["gripper_series"]["values_mm"]],
        [float(value) for value in manifest["gripper_series"]["times_monotonic_s"]],
        float(manifest["release_threshold_m"]),
    )
    crossing_result["clock"] = manifest["gripper_series"]["clock"]
    crossing_result["timestamp_source"] = manifest["gripper_series"][
        "timestamp_source"
    ]
    complete = build_complete(
        manifest, top, independent, open_event, crossing_result, meta
    )
    missing = build_missing_clock(complete)
    side_host_read = build_side_host_read(manifest, independent)
    packet, labels, packet_md = blind_packet(manifest, independent)

    source_hashes = {
        "manifest": sha256(manifest_path),
        "capture_meta_1201": sha256(meta_path),
        "open_event": sha256(resolve(root, manifest["open_event"]["path"])),
        "side_measure": sha256(resolve(root, manifest["side_capture"]["recorded_measure"])),
        "side_ref": sha256(resolve(root, "servo_session/runs_20261205/side_ref.json")),
        **independent_hashes,
    }
    candidate_image = resolve(root, manifest["top_capture"]["candidate_image"])
    if not candidate_image.is_file():
        raise SystemExit(f"candidate image missing: {candidate_image}")
    candidate_digest = sha256(candidate_image)
    blind_digests = {frame["sha256"] for frame in independent}
    overlap = sorted({candidate_digest} & blind_digests)
    if overlap:
        raise SystemExit(
            "candidate and blind frames overlap: " + ", ".join(overlap)
        )
    evidence_separation = {
        "episode_id_match": True,
        "candidate_image": {
            "path": manifest["top_capture"]["candidate_image"],
            "sha256": candidate_digest,
        },
        "blind_frames": [
            {
                "frame_id": frame["frame_id"],
                "path": frame["path"],
                "sha256": frame["sha256"],
            }
            for frame in independent
        ],
        "overlap": overlap,
        "blind_packet_flags": {
            "candidate_data_included": packet["candidate_data_included"],
            "candidate_verdicts_included": packet[
                "candidate_verdicts_included"
            ],
            "ground_truth_included": packet["ground_truth_included"],
        },
    }
    report = {
        "episode_id": manifest["episode_id"],
        "constructed": True,
        "fixture_lock": complete["precollection"]["fixture_lock"],
        "open_request": open_event,
        "gripper_series": crossing_result,
        "evidence_separation": evidence_separation,
        "camera_sources": {
            "top": {
                "source": manifest["top_capture"]["source"],
                "serial": manifest["top_capture"]["serial"],
                "calibration_id": manifest["top_capture"]["calibration_id"],
                "frames": top,
            },
            "side": {
                "source": manifest["side_capture"]["source"],
                "calibration_id": manifest["side_capture"]["calibration_id"],
                "device_time": None,
                "host_read_time": manifest["side_capture"]["host_read_time"],
                "per_frame_depth_mm": manifest["side_capture"]["per_frame_depth_mm"],
                "timestamp_source": "host_read",
            },
            "independent": {
                "calibration_ids": sorted(
                    {frame["calibration_id"] for frame in independent}
                ),
                "frames": independent,
            },
        },
        "records": {
            "complete": "valid / B,S,T success",
            "missing_clock": "invalid / clock_domain_mismatch / T unknown",
            "side_host_read": "invalid / side_time_source_not_captured / T unknown",
        },
        "missing_fields": [
            "open_request.raw_receipt_time — the gateway GRIPPER event has no receipt timestamp",
            "gripper_series.raw_receipt_times — only the closed/open endpoints are recorded; intermediate times are constructed",
            "side_capture.device_time — the D435i v4l2-ctl path writes raw frames only",
            "side_capture.per_frame_timestamp — the recorded P03 series has values but no frame timestamps or frame IDs",
            "top_capture.device_to_host_conversion — host read times are recorded, but no boot-time anchor maps the device clock to host epoch",
            "independent.reviewer_label — the blind packet is a blank template; no independent human label yet",
            "release_threshold — 90 mm is assumed; the real session must pin it from the gripper/tray geometry",
            "operator_authorization — the real pre-collection needs a separate per-session authorization",
        ],
        "source_hashes": source_hashes,
    }

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    for name, record in (
        ("episode_complete", complete),
        ("episode_missing_clock", missing),
        ("episode_side_host_read", side_host_read),
    ):
        (out / f"{name}.jsonl").write_text(
            json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    (out / "blind_packet.json").write_text(
        json.dumps(packet, indent=1) + "\n", encoding="utf-8"
    )
    (out / "blind_labels_template.json").write_text(
        json.dumps(labels, indent=1) + "\n", encoding="utf-8"
    )
    (out / "blind_packet.md").write_text(packet_md, encoding="utf-8")
    (out / "export_report.json").write_text(
        json.dumps(report, indent=1) + "\n", encoding="utf-8"
    )
    (out / "export_report.md").write_text(
        render_report(report), encoding="utf-8"
    )
    print(render_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
