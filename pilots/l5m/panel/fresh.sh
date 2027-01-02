#!/usr/bin/env bash
# Run from the extracted package with the interpreter and directories passed as absolute paths.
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
  "$py" -B cold.py "$weights" "$out/cold" "$name"
done
"$py" -B analyze.py "$out/results" "$out/records"
"$py" -B verify.py "$out/results" "$out/records" "$out/cold"
"$py" -B independent.py "$out/records" > "$out/independent.json"
cmp "$out/results/independent.json" "$out/independent.json"
echo 'Comparing decision summaries. Floating-point changes are possible.'
diff -u ../results/primary.csv "$out/results/primary.csv"
diff -u ../results/votes.csv "$out/results/votes.csv"
