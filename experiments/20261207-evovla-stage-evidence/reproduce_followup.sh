#!/usr/bin/env bash
# Reproduce the follow-up three-group replay and the invalid-input before/after.
#
#   bash reproduce_followup.sh
#
# The original v1 snapshot is reproduced first (and its hashes are printed),
# then the v2 harness writes the `_v2` artifacts. The frozen manifests are not
# rewritten.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"

echo "== original v1 snapshot (tools/replay_v1_snapshot.py) =="
bash "$HERE/reproduce.sh"

echo
echo "== follow-up v2 (replay.py: B / B+spatial / B+spatial+temporal) =="
"$PYTHON" "$HERE/replay.py" --self-test
"$PYTHON" "$HERE/replay.py" \
  --episodes "$HERE/data/episodes.jsonl" \
  --constructed "$HERE/data/constructed.jsonl" \
  --json "$HERE/data/replay_results_v2.json" \
  --markdown "$HERE/data/replay_summary_v2.md"

echo
echo "== invalid-input before/after =="
"$PYTHON" "$HERE/tools/anomaly_before_after.py" \
  --out-json "$HERE/data/anomaly_before_after.json" \
  --out-markdown "$HERE/data/anomaly_before_after.md"

echo
echo "artifact hashes:"
sha256sum \
  "$HERE/data/replay_results.json" \
  "$HERE/data/replay_summary.md" \
  "$HERE/data/replay_results_v2.json" \
  "$HERE/data/replay_summary_v2.md" \
  "$HERE/data/anomaly_before_after.json" \
  "$HERE/data/anomaly_before_after.md"
