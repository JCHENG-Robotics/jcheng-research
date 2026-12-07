#!/usr/bin/env bash
# Reproduce the MVE-2 offline import + constructed acceptance.
#
#   bash reproduce_mve2.sh
#
# The original MVE-1 frozen data and results are not touched. The MVE-2 outputs
# go to data/mve2_run/.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"

"$PYTHON" "$HERE/tools/mve2_import.py" --self-test
"$PYTHON" "$HERE/tools/mve2_run.py" \
  --input "$HERE/data/mve2_constructed.jsonl" \
  --out-dir "$HERE/data/mve2_run"

echo
echo "artifact hashes:"
sha256sum \
  "$HERE/data/mve2_constructed.jsonl" \
  "$HERE/data/mve2_run/episodes.jsonl" \
  "$HERE/data/mve2_run/import_report.json" \
  "$HERE/data/mve2_run/import_report.md" \
  "$HERE/data/mve2_run/replay_results.json" \
  "$HERE/data/mve2_run/replay_summary.md" \
  "$HERE/data/mve2_run/acceptance.json" \
  "$HERE/data/mve2_run/acceptance.md"
