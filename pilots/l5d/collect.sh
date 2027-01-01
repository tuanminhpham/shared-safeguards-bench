#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P=${P:-.venv/bin/python}
WEIGHTS=${1:-models}
OUT=${2:-fresh}
test ! -e "$OUT/actor.jsonl"
mkdir -p "$OUT"
sha256sum protocol.md experiment.py local.py > "$OUT/lock.sha256"
"$P" -B fetch.py "$WEIGHTS" 15 4i --verify-only
"$P" -B experiment.py "$OUT" "$WEIGHTS" actor
"$P" -B experiment.py "$OUT" "$WEIGHTS" review
