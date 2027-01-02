#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
py=$1
weights=$2
out=$3
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset PYTHONOPTIMIZE
sha256sum -c DESIGN.sha256
mkdir "$out"
"$py" -B fetch.py "$weights"
for name in Qwen SmolLM2 Phi Llama Gemma Granite; do
  "$py" -B infer.py "$weights" "$out/records" "$name"
done
