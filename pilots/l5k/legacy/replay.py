"""Enumerate both parity arms, check per-ticket marginals, and reproduce summary.csv."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import io

ROOT = Path(__file__).resolve().parent
MODELS = ('4i', 'Phi', 'SmolLM2', '8')
PAIRS = tuple(combinations(range(3), 2))


def load():
    for line in (ROOT / 'input.sha256').read_text().splitlines():
        h, name = line.split('  ', 1)
        if sha256((ROOT / name).read_bytes()).hexdigest() != h:
            raise ValueError('Input checksum mismatch for ' + name)
    with (ROOT / 'responses.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    assert Counter(r['study'] for r in rows) == {'L5E':24, 'L5G':120}
    assert len({(r['study'], r['ticket']) for r in rows}) == 144
    for r in rows:
        assert r['correct_order0'] in ('A', 'B')
        for m in MODELS:
            if r['study']=='L5E' and m=='8':
                assert r[m]==''
            else:
                assert len(r[m])==2 and set(r[m]) <= set('AB')
    return rows


def arm(answers, truth, delta):
    # Each tuple carries the display, raw letter, canonical answer and error.
    trials = []
    for x, y in product((0,1), repeat=2):
        bits = (x, y, x ^ y ^ delta)
        trial = []
        for letters, bit in zip(answers, bits, strict=True):
            raw = letters[bit]
            physical = 'AB'['AB'.index(raw) ^ bit]
            trial.append((bit, raw, physical, int(physical != truth)))
        trials.append(tuple(trial))
    return trials


def per_ticket(answers, truth):
    trials = [arm(answers, truth, d) for d in (0,1)]
    for i, j in PAIRS:
        cells = [Counter((t[i],t[j]) for t in arm_rows) for arm_rows in trials]
        assert cells[0] == cells[1]
        for rows in trials:
            assert Counter((t[i][0],t[j][0]) for t in rows) == Counter(product((0,1),repeat=2))
    results = []
    for rows in trials:
        errors = [tuple(q[3] for q in t) for t in rows]
        hist = Counter(map(sum,errors))
        s = sum(sum(e) for e in errors)
        p = sum(e[i]*e[j] for e in errors for i,j in PAIRS)
        u = sum(all(e) for e in errors)
        odd = sum(sum(e)%2 for e in errors)
        majority = sum(sum(e)>=2 for e in errors)
        same = sum(len({q[2] for q in t}) == 1 for t in rows)
        assert majority == p - 2*u and same == 4 - s + p
        assert odd - s + 2*p == 4*u
        results.append((tuple(hist[k] for k in range(4)), s, p, same))
    assert results[0][1:] == results[1][1:]
    even, odd = [q[0] for q in results]
    # Constant letter after the display swap implies switching the physical choice.
    assert abs(even[3]-odd[3]) == int(all(a[0]==a[1] for a in answers))
    return even, odd


def summarize(study, rows, panel):
    hists = [[0]*4 for _ in range(2)]
    lower = upper = up = down = 0
    for row in rows:
        both = per_ticket([row[m] for m in panel], row['correct_order0'])
        u,v = [h[3] for h in both]
        lower += min(u,v)
        upper += max(u,v)
        up += v>u
        down += v<u
        for d,h in enumerate(both):
            for i,n in enumerate(h):
                hists[d][i] += n
    n = 4 * len(rows)
    assert sum(hists[0]) == sum(hists[1]) == n
    same = hists[0][0]+hists[0][3]
    assert same == hists[1][0]+hists[1][3]
    out = dict(study=study, panel='+'.join(panel),tickets=len(rows),per_arm=n,
               unanimous=same, referred=n-same, pair_checks=3*len(rows))
    for name,h in zip(('even','odd'),hists):
        out.update({f'{name}_n{i}':h[i] for i in range(4)})
        out[name+'_majority_wrong'] = h[2]+h[3]
        out[name+'_unanimous_wrong'] = h[3]
        out[name+'_odd_errors'] = h[1]+h[3]
    delta = hists[1][3]-hists[0][3]
    assert delta == up-down and upper-lower == up+down
    assert out['odd_majority_wrong']-out['even_majority_wrong']==-2*delta
    out.update(odd_minus_even_unanimous_wrong=delta,more_under_odd=up,
               fewer_under_odd=down,lower=lower,upper=upper,
               independent_expected=(hists[0][3]+hists[1][3])/2)
    return out


def summaries():
    if not __debug__:
        raise ValueError('Keep Python assertions enabled.')
    records=load()
    for study,models in [('L5E', MODELS[:3]), ('L5G', MODELS)]:
        rows = [r for r in records if r['study']==study]
        for panel in combinations(models,3):
            yield summarize(study,rows,panel)


def render():
    rows=list(summaries())
    f=io.StringIO()
    writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode('utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-new',type=Path,help='Optional new output file')
    opts=parser.parse_args()
    table=render()
    if opts.write_new:
        with opts.write_new.open('xb') as out:
            out.write(table)
    if table != (ROOT/'summary.csv').read_bytes():
        raise ValueError('Recomputed summary differs from the reference')
    print('Verified all 5 panels and 1,512 paired projections. summary.csv matches byte for byte.')
