#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P=${P:-python3}
raw=${1:-raw}
dest=${2:-reproduced}
[[ ! -e "$dest" ]] || { echo "Please give a new output directory" >&2; exit 1; }
sha256sum -c DESIGN.sha256 SECONDARY.sha256 FOCUSED.sha256 UPGRADE.sha256
"$P" -B analyze.py "$raw" "$dest"
"$P" -B crosscheck.py "$raw" "$dest"
"$P" -B sensitivity.py "$dest"
"$P" -B extras.py "$dest"
"$P" -B upgraded_results.py "$raw" "$dest"
"$P" -B check_focus.py "$raw" "$dest"
if [[ "$raw" == raw ]]; then
  diff -qr outputs "$dest"
  echo 'Reference replay matched every CSV byte.'
fi
