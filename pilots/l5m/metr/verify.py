"""Independently check first-draw duration exchanges from original source rows."""
from pathlib import Path
from collections import defaultdict
import csv, hashlib, json, sys
import numpy as np
from extract import HERE, CHECKSUMS


def check(v, src):
    name = f"runs_{v}.jsonl"
    raw = (src / name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CHECKSUMS[name]
    aliases = defaultdict(list)
    for line in raw.splitlines():
        r = json.loads(line)
        if r["alias"] != "human":
            aliases[r["alias"]].append((r["run_id"], r["human_minutes"], int(r["score_binarized"])))
    with (HERE / 'results' / 'ledgers.csv').open() as f:
        ids = {(int(r['alias']), int(r['pct_pool']), r['policy']): r for r in csv.DictReader(f)
               if r['release'] == '1.'+str(v)}
    comparisons = 0
    for i, alias in enumerate(sorted(aliases)):
        records = aliases[alias]
        n = len(records)
        rng = np.random.default_rng(511301+10000*v+i)
        random_reserve = rng.random(n)
        rng.bit_generator.advance(199*n)
        u = rng.random(n)
        perm = sorted(range(n), key=random_reserve.__getitem__)
        for pct in (1,5,10):
            k = n*pct//100
            original = set(perm[k:])
            for policy, sign in [('swap_long', -1), ('swap_short', 1), ('swap_random', 0)]:
                omit = set(sorted(original, key=lambda j:(sign*records[j][1], u[j]))[:k])
                new = set(range(n))-omit
                before, after = ({records[j][0] for j in roster} for roster in (original, new))
                row = ids[i, pct, policy]
                assert len(before-after)==len(after-before)==k
                assert int(row['missing']) == int(row['unexpected']) == k
                for sel, label in [(original, 'before'), (new, 'after')]:
                    assert int(row[label+'_n']) == len(sel)
                    assert int(row[label+'_correct']) == sum(records[j][2] for j in sel)
                comparisons += 1
    print(f'Original 1.{v} rows match {comparisons} first-draw exchanges across {len(aliases)} aliases.')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run python3 -B verify.py RAW_DIRECTORY with assertions enabled.')
    for version in (1,0):
        check(version, Path(sys.argv[1]))
