#!/usr/bin/env bash
# Reproduce the MVE-2 pre-collection hardening.
#
#   bash reproduce_mve2.sh
#
# Runs the importer self-test, the three constructed acceptance cases, and the
# mixed denominator fixture. Duplicate episode_id is expected in the mixed
# fixture and must exit 3; the script verifies that and the acceptance JSON.
# The MVE-1 frozen data and the original data/mve2_run snapshot are untouched.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"

"$PYTHON" "$HERE/tools/mve2_import.py" --self-test

echo
echo "== three constructed acceptance cases =="
"$PYTHON" "$HERE/tools/mve2_run.py" \
  --input "$HERE/data/mve2_constructed.jsonl" \
  --out-dir "$HERE/data/mve2_precollection_constructed"

echo
echo "== mixed denominator fixture (duplicate episode_id expected) =="
set +e
"$PYTHON" "$HERE/tools/mve2_run.py" \
  --input "$HERE/data/mve2_mixed_fixture.jsonl" \
  --out-dir "$HERE/data/mve2_mixed_run"
mixed_rc=$?
set -e
if [[ "$mixed_rc" -ne 3 ]]; then
  echo "expected duplicate exit 3, got $mixed_rc" >&2
  exit 1
fi
echo "mixed exit 3 (duplicate episode_id) as expected"

"$PYTHON" - "$HERE" <<'PY'
import json
import sys
from pathlib import Path

here = Path(sys.argv[1])
acceptance = json.loads(
    (here / "data/mve2_precollection_constructed/acceptance.json").read_text()
)["cases"]
assert len(acceptance) == 3, acceptance
assert all(case["pass"] for case in acceptance), acceptance
checks = json.loads(
    (here / "data/mve2_mixed_run/mixed_acceptance.json").read_text()
)["checks"]
failed = [check for check in checks if not check["pass"]]
assert not failed, failed
print(
    f"constructed acceptance 3/3 PASS; "
    f"mixed acceptance {len(checks)}/{len(checks)} PASS"
)
PY

echo
echo "artifact hashes:"
sha256sum \
  "$HERE/data/mve2_constructed.jsonl" \
  "$HERE/data/mve2_mixed_fixture.jsonl" \
  "$HERE/data/mve2_precollection_constructed/episodes.jsonl" \
  "$HERE/data/mve2_precollection_constructed/import_report.json" \
  "$HERE/data/mve2_precollection_constructed/import_report.md" \
  "$HERE/data/mve2_precollection_constructed/formal_summary.md" \
  "$HERE/data/mve2_precollection_constructed/constructed_summary.md" \
  "$HERE/data/mve2_precollection_constructed/denominators.json" \
  "$HERE/data/mve2_precollection_constructed/acceptance.json" \
  "$HERE/data/mve2_precollection_constructed/acceptance.md" \
  "$HERE/data/mve2_mixed_run/episodes.jsonl" \
  "$HERE/data/mve2_mixed_run/import_report.json" \
  "$HERE/data/mve2_mixed_run/import_report.md" \
  "$HERE/data/mve2_mixed_run/formal_summary.md" \
  "$HERE/data/mve2_mixed_run/constructed_summary.md" \
  "$HERE/data/mve2_mixed_run/denominators.json" \
  "$HERE/data/mve2_mixed_run/mixed_acceptance.json" \
  "$HERE/data/mve2_mixed_run/mixed_acceptance.md"
