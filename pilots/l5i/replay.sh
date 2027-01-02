#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P=${P:-python3}
N=${N:-4}
NEW=${1:-rebuilt}
if [[ -e "$NEW" ]]; then echo "Choose a new output directory" >&2; exit 1; fi
sha256sum -c PLAN.sha256
"$P" -B gate/gate.py check gate/trials.csv
"$P" -B live.py check raw/live.json
"$P" -B study.py primary "$N" "$NEW"
"$P" -B study.py extra "$N" "$NEW"
"$P" -B controls_check.py "$N" "$NEW"
"$P" -B cap_check.py "$N" "$NEW"
sha256sum -c DISPLAY.sha256
"$P" -B display_check.py "$N" "$NEW"
"$P" -B summarize.py "$NEW"
"$P" -B checks.py "$NEW"
diff -qr out "$NEW"
echo "MATCH. All replay outputs agree byte for byte."
