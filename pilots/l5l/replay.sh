#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for f in SHA256SUMS PLAN.sha256 EXTRA.sha256 PRIORITY.sha256; do sha256sum --quiet -c "$f"; done
python3 -B -m unittest test_gate
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for script in main operations verify robust priority faith; do python3 -B "$script.py" "$tmp/csv"; done
diff -ru results "$tmp/csv"
python3 -B explorer.py "$tmp/explorer.html"
cmp L5L_Explorer.html "$tmp/explorer.html"
echo "All numerical results and the offline explorer match."
