#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
test "$#" -ge 1
dst=$1
mkdir "$dst"
src=${2:-panel/records}
sha256sum --quiet -c STUDY.sha256 ANALYSIS.sha256
python3 -B study/scores.py "$src" "$dst/outputs"
python3 -B study/physical.py "$dst/outputs" "$dst/clock" dev
python3 -B study/verify.py "$dst/outputs" "$dst/clock" dev
python3 -B study/physical.py "$dst/outputs" "$dst/clock" test
python3 -B study/analyze.py "$dst/outputs" "$dst/clock"
python3 -B study/supplement.py "$dst/outputs" "$dst/clock"
python3 -B audit/verify.py --records "$src" --clock "$dst/clock" --outputs "$dst/outputs" --shadow
python3 -B transfer/workflow.py "$dst/outputs/profiles.csv" "$dst/transfer"
python3 -B transfer/check.py "$dst/outputs/profiles.csv" "$dst/transfer"
