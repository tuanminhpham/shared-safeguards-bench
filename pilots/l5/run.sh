#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./environment.sh
P="${VENV:-.venv}/bin/python"
DEST="${1:?Usage: bash run.sh NEW_DIRECTORY}"
if [ -e "$DEST" ]; then echo "Choose a fresh destination"; exit 2; fi
mkdir -p "$DEST"
(
set -x
"$P" -B -VV
"$P" -B tests.py
"$P" -B concurrency.py --self-test
"$P" -B l5.py --config config.json --out "$DEST/data"
"$P" -B crosscheck.py --out "$DEST/data"
"$P" -B analyze.py --out "$DEST/data"
"$P" -B matched.py --out "$DEST/data"
N=$("$P" -c "import json; print(json.load(open('config.json'))['witness_repeats'])")
"$P" -B concurrency.py --input "$DEST/data/witness.json" --out "$DEST/data/concurrency" --repeats "$N"
"$P" -B field_probe.py --out "$DEST/data/fields"
"$P" -B field_checks.py --out "$DEST/data/fields"
"$P" -B text_probe.py --input text --out "$DEST/data/text"
cat "$DEST/data/fields/summary.json" "$DEST/data/fields/enhanced.json"
cat "$DEST/data/concurrency/summary.csv"
) 2>&1 | tee "$DEST/commands.log"
