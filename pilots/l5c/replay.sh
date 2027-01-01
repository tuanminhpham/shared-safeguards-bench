#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
OUT="${1:-derived}"
if test -e "$OUT"; then echo "Select a fresh output directory" >&2;exit 2;fi
sha256sum --check SHA256SUMS
python3 -B -m unittest discover -q -s . -p 'test_*.py'
python3 -B analyze.py reference "$OUT"
diff -r --brief summaries "$OUT"
echo 'PASS: all published analysis files reproduced from recorded logs.'
