#!/usr/bin/env bash
# Fresh CPU engineering run. No API. All smoke and threshold failures must be reported.
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
d="${1:-runs/new}"
if [[ -e "$d" ]]; then echo "Choose a fresh directory" >&2; exit 2;fi
mkdir -p "$d"
P=.venv/bin/python
Q=avx2/.venv/bin/python
$P -B fetch.py models --verify-only
$Q -B host.py > "$d/host-v1.json"
$P -B host.py > "$d/host.json"
$Q -B actions.py 15 models "$d/actor15" routine:100 fit:64 cal:88 check:64 trial:200
$P -B protocol.py models "$d/low" 05 15
$P -B screen.py "$d/low"
$P -B desk.py 4i models "$d/actor4" routine:100 trial:180
$P -B numeric.py 15 models "$d/num15" routine:100 trial:180
$P -B joint.py run 4i models "$d/joint4.jsonl" --worlds 80 --seed 27085
$P -B swap.py run models "$d/swap.jsonl"
for n in 240 320;do
 count=$(grep -c '"action":"publish"' "$d/actor4/trial.jsonl" || true)
 if ((count<160)); then $P -B desk.py 4i models "$d/actor4" trial:"$n";fi
done
count=$(grep -c '"action":"publish"' "$d/actor4/trial.jsonl" || true)
if ((count<160)); then echo "Shortfall: $count publishes. Only complete groups can run. No qualification." >&2;fi
if ((count>=4)); then
  $P -B pipeline.py models "$d" actor4 main ablation screen strong
else
  echo "No complete V2 group. No V2 timing." >&2
  $P -B extra.py models "$d/large"
  echo '[]' > "$d/panels.json"
fi
$P -B decision.py models "$d"
$P -B analyze.py "$d" "$d/derived"
