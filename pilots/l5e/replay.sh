#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P="${P:-python3}"
"$P" -c "import sys;assert sys.version_info[:2]==(3,12) and __debug__"
sha256sum -c SHA256SUMS --quiet
"$P" -B -m unittest discover -v
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$P" -B analyze.py raw "$tmp/check"
diff -qr outputs "$tmp/check"
echo "All reference tables match byte for byte."
