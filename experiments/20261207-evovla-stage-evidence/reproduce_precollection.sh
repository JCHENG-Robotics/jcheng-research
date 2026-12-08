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

# Fixture-lock regression: a manifest that claims real/independent must still
# be exported as constructed and must contribute zero formal records.
variant_tmp="$(mktemp -d)"
"$PYTHON" "$HERE/tools/export_precollection.py" \
  --root "$ROOT" \
  --manifest "$HERE/data/mve2_precollection/manifest_real_variant.json" \
  --out-dir "$variant_tmp/export" \
  >/dev/null
"$PYTHON" "$HERE/tools/mve2_run.py" \
  --input "$variant_tmp/export/episode_complete.jsonl" \
  --out-dir "$variant_tmp/run" \
  >/dev/null

# Capture wiring: plan, replay fixture and blind-packet merge.
"$PYTHON" "$HERE/tools/capture_precollection.py" \
  --mode plan \
  --root "$ROOT" \
  --manifest "$HERE/data/mve2_precollection/manifest.json" \
  > "$HERE/data/mve2_precollection/capture_plan.md"
grep -q -- '--side-measure-json' \
  "$HERE/data/mve2_precollection/capture_plan.md" || {
  echo "capture plan is missing --side-measure-json" >&2
  exit 1
}
"$PYTHON" "$HERE/tools/capture_precollection.py" \
  --mode replay \
  --root "$ROOT" \
  --manifest "$HERE/data/mve2_precollection/manifest.json" \
  --out-dir "$HERE/data/mve2_precollection/capture_replay"
"$PYTHON" "$HERE/tools/mve2_run.py" \
  --input "$HERE/data/mve2_precollection/capture_replay/episode_capture.jsonl" \
  --out-dir "$HERE/data/mve2_precollection/capture_replay/run" \
  >/dev/null
"$PYTHON" "$HERE/tools/merge_blind_label.py" \
  --root "$ROOT" \
  --record "$HERE/data/mve2_precollection/capture_replay/episode_capture.jsonl" \
  --packet "$HERE/data/mve2_precollection/capture_replay/blind_packet.json" \
  --labels "$HERE/data/mve2_precollection/blind_labels_completed_fixture.json" \
  --out "$HERE/data/mve2_precollection/capture_replay/episode_labeled.jsonl"
"$PYTHON" "$HERE/tools/mve2_run.py" \
  --input "$HERE/data/mve2_precollection/capture_replay/episode_labeled.jsonl" \
  --out-dir "$HERE/data/mve2_precollection/capture_replay/run_labeled" \
  >/dev/null

"$PYTHON" - "$HERE" "$variant_tmp" <<'PY'
import json
import sys
from pathlib import Path

here = Path(sys.argv[1])
variant = Path(sys.argv[2])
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

variant_report = json.loads(
    (variant / "export" / "export_report.json").read_text()
)
assert variant_report["fixture_lock"]["requested_source"] == "pre_collection", variant_report
assert variant_report["fixture_lock"]["requested_independence"] == "independent", variant_report
assert variant_report["fixture_lock"]["forced_source"] == "constructed", variant_report
assert variant_report["fixture_lock"]["forced_independence"] == "constructed", variant_report

variant_row = json.loads(
    (variant / "run" / "import_report.json").read_text()
)["rows"][0]
assert variant_row["source"] == "constructed", variant_row
assert variant_row["trial_class"] == "constructed", variant_row
assert variant_row["formal_eligible"] is False, variant_row
variant_den = json.loads((variant / "run" / "denominators.json").read_text())
assert variant_den["summary"]["formal_eligible"] == 0, variant_den
assert variant_den["formal"]["records"] == 0, variant_den
assert variant_den["constructed"]["records"] == 1, variant_den

capture_row = json.loads(
    (base / "capture_replay" / "run" / "import_report.json").read_text()
)["rows"][0]
assert capture_row["status"] == "invalid", capture_row
assert capture_row["reason"] == "side_time_source_not_captured", capture_row
assert capture_row["verdicts"]["temporal"]["label"] == "unknown", capture_row
assert capture_row["formal_eligible"] is False, capture_row

labeled = json.loads(
    (base / "capture_replay" / "episode_labeled.jsonl").read_text().splitlines()[0]
)
assert labeled["ground_truth"]["label"] == "seated", labeled
assert labeled["ground_truth"]["independence"] == "independent", labeled
assert (
    labeled["precollection"]["blind_label"]["candidate_blind_path_overlap"]
    == []
), labeled
assert (
    labeled["precollection"]["blind_label"]["candidate_blind_hash_overlap"]
    == []
), labeled

labeled_row = json.loads(
    (base / "capture_replay" / "run_labeled" / "import_report.json").read_text()
)["rows"][0]
assert labeled_row["ground_truth_label"] == "success", labeled_row
assert labeled_row["independence"] == "independent", labeled_row
assert labeled_row["reason"] == "side_time_source_not_captured", labeled_row
assert labeled_row["verdicts"]["temporal"]["label"] == "unknown", labeled_row
assert labeled_row["formal_eligible"] is False, labeled_row
labeled_den = json.loads(
    (base / "capture_replay" / "run_labeled" / "denominators.json").read_text()
)
assert labeled_den["summary"]["formal_eligible"] == 0, labeled_den

print(
    "PASS complete=valid/T-success; "
    "missing-clock=clock_domain_mismatch/T-unknown; "
    "side-host-read=side_time_source_not_captured/T-unknown; "
    "fixture-lock requested real/independent -> constructed/formal=0; "
    "capture-replay side-host-read -> T-unknown/formal=0; "
    "blind label merged with frame/hash separation; "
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
  "$HERE/data/mve2_precollection/run_side_host_read/import_report.json" \
  "$HERE/data/mve2_precollection/capture_plan.md" \
  "$HERE/data/mve2_precollection/capture_replay/episode_capture.jsonl" \
  "$HERE/data/mve2_precollection/capture_replay/episode_labeled.jsonl" \
  "$HERE/data/mve2_precollection/capture_replay/capture_session.json" \
  "$HERE/data/mve2_precollection/capture_replay/blind_packet.json" \
  "$HERE/data/mve2_precollection/capture_replay/run/import_report.json" \
  "$HERE/data/mve2_precollection/capture_replay/run_labeled/import_report.json"
