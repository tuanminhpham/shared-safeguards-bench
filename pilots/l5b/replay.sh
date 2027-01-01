#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
PY="${PY:-python3}"
out="${1:-derived}"
if [[ -e "$out" ]];then echo "Choose a new directory";exit 2;fi
mkdir "$out"
"$PY" -B external.py --out "$out/heldout.jsonl"
"$PY" -B transfer.py --out "$out/transfer.jsonl"
cmp "$out/heldout.jsonl" input/heldout.jsonl
cmp "$out/transfer.jsonl" input/transfer.jsonl
"$PY" -B analyze.py --input reference --out "$out/analysis" |tee "$out/analysis.log"
diff -rq reference/analysis "$out/analysis"
echo "PASS replay of recorded data: all analysis outputs identical."
