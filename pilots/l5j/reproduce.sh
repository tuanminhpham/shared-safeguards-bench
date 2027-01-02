#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python3 -B independent.py
for job in replay display holdout triad sensitivity fixtures; do
  python3 -B "$job.py" "$out"
done
python3 -B checks.py "$out"
diff -ru results "$out"
echo 'Rebuilt every archived table and fixture byte for byte.'
