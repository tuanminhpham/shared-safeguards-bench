#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
weights=${1:-weights}
dst=${2:-newrun}
P=${P:-env/fast/.venv/bin/python}
[[ ! -e "$dst" ]] || { echo "Choose a new run directory";exit 1; }
mkdir -p "$dst/raw"
"$P" -B fetch.py "$weights" 4i Phi SmolLM2 8 --verify-only
for m in 4i Phi SmolLM2;do "$P" -B collect.py "$weights" "$dst/raw" "$m";done
"$P" -B benchmark.py "$dst/raw"
"$P" -B generation.py "$weights" "$dst/raw"
for m in 4i Phi SmolLM2;do "$P" -B focused.py "$weights" "$dst/raw" "$m";done
"$P" -B upgrade.py "$weights" "$dst/raw" 8
P="$P" bash replay.sh "$dst/raw" "$dst/outputs"
"$P" -B compare.py outputs "$dst/outputs"
