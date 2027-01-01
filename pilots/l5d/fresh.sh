#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P=${P:-.venv/bin/python}
weights=${1:-models}
work=${2:-run1}
test ! -e "$work"
mkdir -p "$work"
"$P" -B fetch.py "$weights" 15 4i --verify-only
P="$P" bash collect.sh "$weights" "$work/raw"
"$P" -B live.py "$work/raw" "$weights"
"$P" -B alternate.py "$work/raw" "$weights"
"$P" -B ordinal.py "$work/raw" "$weights"
"$P" -B tables.py "$work/raw" "$work/out"
"$P" -B verify.py "$work/out" "$work/raw"
