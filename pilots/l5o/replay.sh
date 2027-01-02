#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 - <<'PY'
import sys,numpy
assert sys.version_info[:2]==(3,12) and numpy.__version__=='2.3.5'
PY
sha256sum --quiet -c SHA256SUMS
sha256sum -c STUDY.sha256 ANALYSIS.sha256
(cd panel; sha256sum -c DESIGN.sha256)
(cd shadow; sha256sum -c PROTOCOL.sha256)
(cd transfer; sha256sum -c PLAN.sha256 SOFTWARE.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B study/scores.py panel/records "$tmp/outputs"
python3 -B study/verify.py "$tmp/outputs" clock dev
python3 -B study/analyze.py "$tmp/outputs" clock
python3 -B study/supplement.py "$tmp/outputs" clock
diff -qr outputs "$tmp/outputs"
python3 -B audit/check_controls.py
python3 -B audit/verify.py --shadow --outputs "$tmp/outputs"
python3 -B transfer/workflow.py "$tmp/outputs/profiles.csv" "$tmp/transfer"
python3 -B transfer/check.py "$tmp/outputs/profiles.csv" "$tmp/transfer"
diff -qr transfer/results "$tmp/transfer"
python3 -B shadow/verify.py "$tmp/outputs/shadow_input.csv"
echo "L5O offline replay complete. All primary tables, receipts, decisions and transfer results matched."
