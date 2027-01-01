#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./environment.sh
OUT="${1:-reproduced}"
if [ -e "$OUT" ]; then echo 'Choose a fresh directory';exit 2;fi
bash run.sh "$OUT"
"${VENV:-.venv}/bin/python" -B compare.py reference/data "$OUT/data" |tee "$OUT/comparison.log"
