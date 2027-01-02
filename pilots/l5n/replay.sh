#!/usr/bin/env bash
# Offline replay. Requires NumPy 2.3.5, GNU Make and a Python 3.12 interpreter.
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY'
import sys,numpy as np
assert sys.version_info[:2]==(3,12) and np.__version__=='2.3.5'
PY
sha256sum --quiet -c SHA256SUMS
(cd panel && sha256sum -c DESIGN.sha256)
(cd ci && sha256sum -c PROTOCOL.sha256)
(cd outcomes && sha256sum -c PROTOCOL.sha256)
sha256sum -c ADDENDUM.sha256 ANALYSIS.sha256 EXTENSION.sha256
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B study/main.py "$tmp"
python3 -B study/transfer.py "$tmp"
python3 -B study/supplement.py "$tmp"
python3 -B study/sweep.py "$tmp/ledger.csv" output/sweep.csv "$tmp"
python3 -B study/clock.py "$tmp/ledger.csv" output/clock.csv "$tmp"
python3 -B ci/verify.py "$tmp/ci.csv"
for x in output/*.csv;do
 if [[ "$x" != "output/clock.csv" && "$x" != "output/sweep.csv" ]];then cmp "$x" "$tmp/${x##*/}";fi
done
echo "Every numeric output reproduced from archived inference and clock logs."
