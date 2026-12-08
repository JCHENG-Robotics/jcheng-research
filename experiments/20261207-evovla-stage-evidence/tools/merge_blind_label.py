#!/usr/bin/env python3
"""Verify a blind observation packet and merge its label into the candidate record.

The merge is deliberately fail-closed:

* the packet and label episode_id must match the record;
* every packet frame must exist and match its SHA-256;
* the packet must declare no candidate data, candidate verdicts or prior label;
* the candidate image paths/hashes and the blind frame paths/hashes must not
  overlap;
* the label must be in the packet schema and carry a reviewer, reviewed_at and
  ``independence=independent``.

The merge sets the record's ``ground_truth`` and an audit block; it does not
change the execution/timing fields. A record whose side depth is host-read only
therefore remains invalid for the temporal verdict even after the label is
merged.

Usage:
    python3 tools/merge_blind_label.py \
      --root /path/to/jcheng-robotics \
      --record data/mve2_precollection/capture_replay/episode_capture.jsonl \
      --packet data/mve2_precollection/capture_replay/blind_packet.json \
      --labels data/mve2_precollection/blind_labels_completed_fixture.json \
      --out data/mve2_precollection/capture_replay/episode_labeled.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    record = json.loads(
        args.record.read_text(encoding="utf-8").splitlines()[0]
    )
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    root = args.root.resolve()

    episode_id = record["episode_id"]
    if packet.get("episode_id") != episode_id:
        raise SystemExit("packet episode_id does not match the record")
    if labels.get("episode_id") != episode_id:
        raise SystemExit("label episode_id does not match the record")
    if packet.get("candidate_data_included") is not False:
        raise SystemExit("packet declares candidate data")
    if packet.get("candidate_verdicts_included") is not False:
        raise SystemExit("packet declares candidate verdicts")
    if packet.get("ground_truth_included") is not False:
        raise SystemExit("packet declares a prior ground truth")

    allowed = {item["value"] for item in packet["label_schema"]}
    label = labels.get("label")
    if label not in allowed:
        raise SystemExit(f"label {label!r} is not in the packet schema")
    if not labels.get("reviewer") or not labels.get("reviewed_at"):
        raise SystemExit("label needs reviewer and reviewed_at")
    if labels.get("independence") != "independent":
        raise SystemExit("label independence must be independent")

    blind_paths = set()
    blind_hashes = set()
    for frame in packet["frames"]:
        path = resolve(root, frame["path"])
        if not path.is_file():
            raise SystemExit(f"blind frame missing: {path}")
        digest = sha256(path)
        if digest != frame["sha256"]:
            raise SystemExit(f"blind frame hash mismatch: {frame['path']}")
        blind_paths.add(frame["path"])
        blind_hashes.add(digest)

    candidate_paths = set()
    candidate_hashes = set()
    for frame in record.get("views", {}).get("top", {}).get("frames", []):
        value = frame.get("path")
        if not value:
            continue
        candidate_paths.add(value)
        path = resolve(root, value)
        if path.is_file():
            candidate_hashes.add(sha256(path))
    path_overlap = candidate_paths & blind_paths
    hash_overlap = candidate_hashes & blind_hashes
    if path_overlap or hash_overlap:
        raise SystemExit(
            "candidate and blind evidence overlap: "
            + ", ".join(sorted(path_overlap | hash_overlap))
        )

    packet_hash = sha256(args.packet)
    labels_hash = sha256(args.labels)
    record["ground_truth"] = {
        "label": label,
        "source": "blind_packet",
        "confidence": "high",
        "independence": "independent",
        "reviewer": labels["reviewer"],
        "note": labels.get("notes", ""),
    }
    record.setdefault("precollection", {})["blind_label"] = {
        "packet_sha256": packet_hash,
        "labels_sha256": labels_hash,
        "label": label,
        "reviewer": labels["reviewer"],
        "reviewed_at": labels["reviewed_at"],
        "candidate_blind_path_overlap": sorted(path_overlap),
        "candidate_blind_hash_overlap": sorted(hash_overlap),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"merged {label} from {args.labels} into {args.record}; "
        f"blind frames={len(packet['frames'])}, overlap=none"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
