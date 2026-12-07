#!/usr/bin/env bash
# Reproduce the ORIGINAL MVE-1 replay snapshot (commit 1cfd999) from the
# committed frozen manifests. The follow-up three-group harness is `replay.py`;
# use `reproduce_followup.sh` for that one.
#
#   bash reproduce.sh              # run the original replay on the frozen data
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

"$PYTHON" "$HERE/tools/replay_v1_snapshot.py" --self-test
"$PYTHON" "$HERE/tools/replay_v1_snapshot.py" \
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
