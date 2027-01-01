#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
p="${FASTPY:-env/fast/.venv/bin/python}"
q="${BASEPY:-env/base/.venv/bin/python}"
models="${1:?Usage: bash fresh.sh models new_directory}"
run="${2:?Use a fresh path}"
[[ ! -e "$run" ]] || { echo "Refusing to reuse $run" >&2; exit 1; }
mkdir -p "$run/raw"
raw="$run/raw"
"$p" -B fetch.py "$models" --verify-only
for section in core challenge;do
  for m in 4i SmolLM2 Phi;do
    OMP_NUM_THREADS=8 taskset -c "${CPU8:-0-7}" "$p" -B collect.py "$models" "$raw" "$m" 8 "$section"
  done
done
for m in 4i SmolLM2 Phi;do
  OMP_NUM_THREADS=4 taskset -c "${CPU4:-0-3}" "$q" -B collect.py "$models" "$raw" "$m" 4 hardware
done
OMP_NUM_THREADS=8 taskset -c "${CPU8:-0-7}" "$p" -B free.py "$models" "$raw"
taskset -c "${CPU1:-8}" "$p" -B race.py "$raw" single_cpu.jsonl
taskset -c "${CPU8:-0-7}" "$p" -B race.py "$raw"
"$p" -B analyze.py "$raw" "$run/outputs"
