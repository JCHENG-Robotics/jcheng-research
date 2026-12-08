#!/usr/bin/env bash
# Reproduce the MVE-2 pre-collection export and offline acceptance.
#
#   JCHENG_ROOT=/path/to/jcheng-robotics bash reproduce_precollection.sh
#
# Writes data/mve2_precollection/export and runs mve2_run.py on:
#   * episode_complete.jsonl        -> valid, B/S/T success
#   * episode_missing_clock.jsonl   -> clock_domain_mismatch, T unknown
#   * episode_side_host_read.jsonl  -> side_time_source_not_captured, T unknown
#
# The complete and missing-clock records are constructed fixtures; the blind
# packet is a template for the first real annotator. No hardware is used.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
ROOT="${JCHENG_ROOT:-$HOME/01_Projects/jcheng-robotics}"

"$PYTHON" "$HERE/tools/export_precollection.py" \
  --root "$ROOT" \
  --manifest "$HERE/data/mve2_precollection/manifest.json" \
  --out-dir "$HERE/data/mve2_precollection/export"

for name in complete missing_clock side_host_read; do
  "$PYTHON" "$HERE/tools/mve2_run.py" \
    --input "$HERE/data/mve2_precollection/export/episode_${name}.jsonl" \
    --out-dir "$HERE/data/mve2_precollection/run_${name}" \
    >/tmp/precollection_${name}.log
done

"$PYTHON" - "$HERE" <<'PY'
import json
import sys
from pathlib import Path

here = Path(sys.argv[1])
base = here / "data/mve2_precollection"

def rows(name):
    return json.loads(
        (base / f"run_{name}" / "import_report.json").read_text()
    )["rows"]

complete = rows("complete")[0]
assert complete["status"] == "valid", complete
assert complete["verdicts"]["temporal"]["label"] == "success", complete
assert complete["timing"]["frame_span_ms"] == 133.492, complete
assert complete["timing"]["release_to_first_ms"] == 284.598, complete
assert complete["timing"]["release_to_last_ms"] == 418.09, complete
assert complete["depth_sequence"]["value_count"] == 4, complete

missing = rows("missing_clock")[0]
assert missing["status"] == "invalid", missing
assert missing["reason"] == "clock_domain_mismatch", missing
assert missing["verdicts"]["temporal"]["label"] == "unknown", missing

side = rows("side_host_read")[0]
assert side["status"] == "invalid", side
assert side["reason"] == "side_time_source_not_captured", side
assert side["verdicts"]["temporal"]["label"] == "unknown", side

packet = json.loads((base / "export" / "blind_packet.json").read_text())
assert packet["candidate_data_included"] is False, packet
assert packet["candidate_verdicts_included"] is False, packet
assert packet["ground_truth_included"] is False, packet
labels = json.loads(
    (base / "export" / "blind_labels_template.json").read_text()
)
assert labels["label"] is None and labels["reviewer"] is None, labels

report = json.loads((base / "export" / "export_report.json").read_text())
assert report["open_request"]["raw_receipt_time"] is None, report
assert report["open_request"]["timestamp_source"] == "missing", report
assert report["gripper_series"]["last_below"]["value_mm"] == 89.8, report
assert report["gripper_series"]["first_crossing"]["value_mm"] == 90.4, report
assert report["gripper_series"]["crossing_interval_ms"] == 50.0, report
assert report["camera_sources"]["side"]["device_time"] is None, report
assert any(
    item.startswith("side_capture.device_time")
    for item in report["missing_fields"]
), report

print(
    "PASS complete=valid/T-success; "
    "missing-clock=clock_domain_mismatch/T-unknown; "
    "side-host-read=side_time_source_not_captured/T-unknown; "
    "blind packet=no candidate data/blank labels"
)
PY

echo
echo "artifact hashes:"
sha256sum \
  "$HERE/data/mve2_precollection/manifest.json" \
  "$HERE/data/mve2_precollection/capture_meta_1201.json" \
  "$HERE/data/mve2_precollection/export/episode_complete.jsonl" \
  "$HERE/data/mve2_precollection/export/episode_missing_clock.jsonl" \
  "$HERE/data/mve2_precollection/export/episode_side_host_read.jsonl" \
  "$HERE/data/mve2_precollection/export/blind_packet.json" \
  "$HERE/data/mve2_precollection/export/blind_labels_template.json" \
  "$HERE/data/mve2_precollection/export/export_report.json" \
  "$HERE/data/mve2_precollection/export/export_report.md" \
  "$HERE/data/mve2_precollection/run_complete/import_report.json" \
  "$HERE/data/mve2_precollection/run_missing_clock/import_report.json" \
  "$HERE/data/mve2_precollection/run_side_host_read/import_report.json"
