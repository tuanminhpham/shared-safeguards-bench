#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P="${P:-python3}"
N="${N:-4}"
DEST="${1:-rebuilt}"
[[ ! -e "$DEST" ]] || { echo 'Choose an unused output directory.' >&2; exit 2; }
sha256sum -c PLAN.sha256
"$P" -B audit_h.py pilot "$N" "$DEST"
"$P" -B audit_h.py wide "$N" "$DEST"
"$P" -B frontier.py "$N" "$DEST"
"$P" -B frontier.py "$N" "$DEST" new
"$P" -B sensitivity.py "$N" "$DEST"
"$P" -B summarise.py "$DEST"
"$P" -B strict.py "$DEST" "$N"
"$P" -B example.py "$DEST"
"$P" -B witness.py >"$DEST/witness.txt"
"$P" -B verify.py "$DEST"
diff -qr -x new.csv -x new.csv.gz out "$DEST"
gzip -cd out/new.csv.gz | cmp - "$DEST/new.csv"
echo "MATCH. All reference results reconstructed."
