#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P="${P:-env/fast/.venv/bin/python}"
weights="${1:-weights}"; out="${2:-fresh_raw}"
[[ ! -e "$out" ]] || { echo "Choose a new directory" >&2; exit 2; }
sha256sum -c PLAN.sha256 EXTRA.sha256 PROBES.sha256 DIAGNOSTIC.sha256 SYNCHRONY.sha256
"$P" -B fetch.py "$weights" --verify-only
for stage in dev loop fixed;do
  for model in 4i Phi SmolLM2 8;do
    "$P" -B infer.py "$weights" "$out" "$model" "$stage"
  done
done
"$P" -B live.py "$weights" "$out"
for model in 4i Phi SmolLM2;do
  "$P" -B normalized.py "$weights" "$out" "$model"
done
"$P" -B compare.py raw "$out"
P="$P" bash replay.sh "$out" "${out}_results"
