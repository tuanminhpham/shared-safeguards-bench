#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset PYTHONOPTIMIZE
sha256sum --quiet -c SHA256SUMS
(cd panel && sha256sum --quiet -c DESIGN.sha256)
(cd control && sha256sum --quiet -c plan.sha256)
(cd metr && sha256sum --quiet -c PROTOCOL.sha256 TRANSFER.sha256)
(cd shadow && sha256sum --quiet -c PROTOCOL.sha256)
sha256sum --quiet -c validation/plan.sha256
python3 -B -c 'import numpy as np;print("NumPy",np.__version__)'
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B panel/structural.py "$work/results"
python3 -B panel/analyze.py "$work/results"
python3 -B panel/verify.py "$work/results"
python3 -B panel/robustness.py "$work/results"
python3 -B validation/checks.py "$work/results"
python3 -B validation/sensitivity.py "$work/results"
diff -ru results "$work/results"
python3 -B shadow/watch.py "$work"
cmp shadow/recorded/shadow.csv "$work/shadow.csv"
python3 -B shadow/compare.py shadow/replicas/inspect_only
python3 -B shadow/compare.py shadow/replicas/metrics_environment
python3 -B control/calibration.py "$work/control"
for name in examples panels proxy_records ranking summary; do
  cmp "control/results/$name.csv" "$work/control/$name.csv"
done
python3 -B metr/replay.py "$work/metr"
diff -ru metr/results "$work/metr"
python3 -B versions/versions.py > "$work/versions.json"
cmp versions/summary.json "$work/versions.json"
python3 -B explorer.py "$work/explorer.html"
cmp L5M_Explorer.html "$work/explorer.html"
echo "Offline replay passed. See REPRODUCE.md for fresh model, source and framework runs."
