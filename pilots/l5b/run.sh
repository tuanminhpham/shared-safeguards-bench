#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P=.venv/bin/python
d="${1:?Usage bash run.sh NEW_OUTPUT [fixed or native]}"
mode="${2:-fixed}"
if test -e "$d"; then echo "Choose a fresh path"; exit 2;fi
mkdir -p "$d"
one=()
two=()
if [[ "$mode" == fixed ]];then
 one=(--deadline-ms "$("$P" -B -c 'import json;print(json.load(open("reference/deadline.json"))["used_ms"])')")
 two=(--deadline-ms "$("$P" -B -c 'import json;print(json.load(open("reference/transfer_deadline.json"))["used_ms"])')")
elif [[ "$mode" != native ]];then echo "use fixed or native";exit 2;fi
(
 set -x
 "$P" -VV
 sha256sum --check MODEL_SHA256SUMS
 "$P" -B external.py --out "$d/heldout.jsonl"
 "$P" -B transfer.py --out "$d/transfer.jsonl"
 cmp "$d/heldout.jsonl" input/heldout.jsonl
 cmp "$d/transfer.jsonl" input/transfer.jsonl
 "$P" -B timing.py --self-test
 "$P" -B -u local.py --out "$d"
 "$P" -B -u race.py --out "$d" "${one[@]}"
 "$P" -B -u extra.py static --out "$d"
 "$P" -B -u extra.py timed --out "$d" "${two[@]}"
 "$P" -B check.py --out "$d"
 "$P" -B analyze.py --input "$d" --out "$d/analysis"
 "$P" -B compare.py reference "$d"
) 2>&1 | tee "$d/commands.log"
