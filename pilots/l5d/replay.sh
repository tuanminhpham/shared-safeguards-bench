#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
out=${1:-rebuilt}
if [[ -e "$out" ]]; then echo "Choose a new destination" >&2; exit 2; fi
sha256sum -c --quiet SHA256SUMS
python3 -B -m unittest -v test_bound test_desk
python3 -B traffic/test_sweep.py -v
python3 -B link/test_link.py -v
python3 -B tables.py raw "$out"
diff -rq outputs "$out"
python3 -B verify.py "$out"
echo "PASS: stored inference and transport logs regenerated every output file byte-for-byte."
