#!/usr/bin/env bash
# Reproduce the MVE-1 replay from the committed frozen manifests.
#
#   bash reproduce.sh              # run the replay on the committed data
#   JCHENG_ROOT=/path bash reproduce.sh --rebuild
#
# --rebuild re-derives episodes.jsonl, constructed.jsonl and sources.json from
# the historical evidence tree. It is read-only against that tree and fails if
# a source file is missing.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"

if [[ "${1:-}" == "--rebuild" ]]; then
  : "${JCHENG_ROOT:?set JCHENG_ROOT to the workspace root for --rebuild}"
  "$PYTHON" "$HERE/tools/build_manifest.py" --root "$JCHENG_ROOT" --out "$HERE/data"
fi

"$PYTHON" "$HERE/replay.py" --self-test
"$PYTHON" "$HERE/replay.py" \
  --episodes "$HERE/data/episodes.jsonl" \
  --constructed "$HERE/data/constructed.jsonl" \
  --json "$HERE/data/replay_results.json" \
  --markdown "$HERE/data/replay_summary.md"

echo
echo "artifact hashes:"
sha256sum \
  "$HERE/data/episodes.jsonl" \
  "$HERE/data/constructed.jsonl" \
  "$HERE/data/sources.json" \
  "$HERE/data/replay_results.json" \
  "$HERE/data/replay_summary.md"
