#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUTF8=1
unset PYTHONOPTIMIZE
sha256sum --quiet -c SHA256SUMS
sha256sum --quiet -c PLAN.sha256
sha256sum --quiet -c EXTENSION.sha256
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python3 -B analyze.py "$out/tables"
python3 -B defenses.py "$out/tables"
python3 -B queues.py "$out/tables"
python3 -B certificate.py "$out/tables"
diff -ru results "$out/tables"
python3 -B demo.py "$out/tables" "$out/viewer.html"
cmp L5K_Explorer.html "$out/viewer.html"
(cd legacy && python3 -B replay.py && python3 -B test_legacy.py)
echo 'PASS. Tables and standalone viewer rebuilt byte for byte.'
