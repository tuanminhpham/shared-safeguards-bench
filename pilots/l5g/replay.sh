#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P="${P:-python3}"
raw="${1:-raw}"; out="${2:-replay}"
if [[ -e "$out" ]]; then echo 'Choose a new output folder.' >&2; exit 2; fi
sha256sum -c PLAN.sha256 EXTRA.sha256 PROBES.sha256 DIAGNOSTIC.sha256 SYNCHRONY.sha256
"$P" -B -m unittest discover -v
mkdir -p "$out"
"$P" -B L5G_exact_check.py >"$out/exact.txt"
"$P" -B audit.py "$raw" "$out"
"$P" -B small.py "$raw" "$out"
"$P" -B orders.py "$raw" "$out"
"$P" -B normscore.py "$raw" "$out"
"$P" -B blocks.py "$raw" "$out"
"$P" -B relaxation.py "$out"
"$P" -B loop.py "$raw" "$out"
"$P" -B wide.py "$raw" "$out"
"$P" -B diagnostic.py "$raw" "$out"
"$P" -B synchrony.py "$raw" "$out"
"$P" -B checks.py "$raw" "$out"
"$P" -B live_check.py "$raw" "$out"
if [[ "$raw" == raw ]];then
  "$P" -B diff_results.py results "$out"
fi
