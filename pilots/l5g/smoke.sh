#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
P="${P:-python3}"; dest="${1:-quick}"
[[ ! -e "$dest" ]] || { echo 'Choose an unused directory' >&2; exit 2; }
sha256sum -c SHA256SUMS
"$P" -B -m unittest discover -q
mkdir -p "$dest"
"$P" -B L5G_exact_check.py > "$dest/exact.txt"
"$P" -B audit.py raw "$dest"
"$P" -B small.py raw "$dest"
"$P" -B orders.py raw "$dest"
"$P" -B normscore.py raw "$dest"
"$P" -B live_check.py raw "$dest"
"$P" -B - "$dest" <<'PY'
import sys
from pathlib import Path
from checks import main as check
from audit import read
from loop import runone
from cards import MODELS
import json,gzip
tables={m:read('raw','loop',m) for m in MODELS}
with gzip.open('results/trajectories.jsonl.gz','rt') as f:
    for line in f:
        r=json.loads(line)
        if r['seed']!=12000:break
        got=runone(12000,r['person'],r['gate'],tables,trace=True)
        assert got==r, r['arm']
p=Path(sys.argv[1])
for f in p.iterdir():
    assert f.read_bytes()==(Path('results')/f.name).read_bytes(),f
print('MATCH: small experiment, timing replay, 20 closed-loop trajectories for seed 12000.')
PY
