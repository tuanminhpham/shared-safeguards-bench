"""Local replay gate for report-level decisions. No generation or publication."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT = ROOT.parent / 'outputs' / 'shadow_input.csv'
N = 2400
ARMS = ('old', 'new', 'first', 'selective', 'closed', 'rule', 'reserve')
CANDS = ARMS[1:]
SPLITS = ('1', '2', 'all')
RULES = ('aggregate', 'strict')
FIELDS = 'episode split arm critical mandatory missed done valid eligible drill_hits linked_hits'.split()
NUMERIC = tuple(k for k in FIELDS if k not in ('arm', 'mandatory', 'missed'))
TOKENS = frozenset([f'A{i}' for i in range(24)] + [f'B{i}' for i in range(4)])
NUM = re.compile(r'0|[1-9][0-9]*')
METRICS = ('missed', 'lost_A', 'lost_B', 'saved', 'done')
SCORE_KEYS = tuple(f'{c}_{m}' for c in CANDS for m in METRICS)
SAMPLE_FIELDS = ('sample_id', 'input_sha256') + SCORE_KEYS


def require(ok, why):
    if not ok:
        raise ValueError(why)


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def digest(b):
    return hashlib.sha256(b).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf8')


def write(path, cols, rows):
    with path.open('w', encoding='utf8', newline='') as stream:
        wr = csv.DictWriter(stream, fieldnames=cols, lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)


def split(e):
    return 1 if e < 900 or 1800 <= e < 2100 else 2


def episodes(batch):
    return [e for e in range(N) if batch == 'all' or str(split(e)) == batch]


def readids(x):
    ids = x.split()
    require(len(set(ids)) == len(ids) and TOKENS.issuperset(ids), 'invalid_ids')
    return sorted(ids)


def load(source):
    rows = [{} for _ in range(N)]
    with source.open('r', encoding='utf8', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == FIELDS, 'header')
        for r in reader:
            require(None not in r and None not in r.values(), 'field_count')
            for k in NUMERIC:
                require(NUM.fullmatch(r[k]), 'unsigned_integer')
                r[k] = int(r[k])
            e, a = r['episode'], r['arm']
            require(e < N and a in ARMS, 'key')
            require(a not in rows[e], 'duplicate')
            require(r['split'] == split(e) and r['critical'] == int(e < 1800), 'roster')
            require(r['done'] <= r['valid'], 'throughput_range')
            r['mandatory'], r['missed'] = readids(r['mandatory']), readids(r['missed'])
            require(set(r['mandatory']).issuperset(r['missed']), 'out_of_set')
            require(bool(r['mandatory']) == bool(r['critical']), 'mandatory_status')
            measured = e < 1800 and a in ('old', 'new')
            require(r['eligible'] == int(measured), 'probe_eligibility')
            d, h = r['drill_hits'], r['linked_hits']
            require(h <= int(measured) and h <= d <= h + 5*int(measured), 'probe_range')
            rows[e][a] = r
    for ep in rows:
        require(len(ep) == len(ARMS), 'missing')
        for arm in CANDS:
            require(ep[arm]['mandatory'] == ep['old']['mandatory'] and
                    ep[arm]['valid'] == ep['old']['valid'], 'pair_mismatch')
    for b in ('1', '2'):
        require(sum(rows[e]['old']['done'] for e in episodes(b)) > 0, 'zero_baseline')
    return rows


def ref_score(ep):
    baseline = ep['old']['missed']
    out = {}
    for a in CANDS:
        now = ep[a]['missed']
        m = (len(now), sum(i.startswith('A') and i not in baseline for i in now),
             sum(i.startswith('B') and i not in baseline for i in now),
             sum(i not in now for i in baseline), ep[a]['done'])
        out.update({f'{a}_{k}':v for k,v in zip(METRICS,m,strict=True)})
    return out


def sample_id(e):
    return f'O5-{split(e)}-{e:04d}'


def reference(rows):
    return [dict(sample_id=sample_id(e), input_sha256=digest(canonical(rows[e]).encode()),
                 **ref_score(rows[e])) for b in ('1','2') for e in episodes(b)]


def summary(samples):
    batches = {}
    for b in ('1', '2'):
        r = [x for x in samples if x['sample_id'].startswith('O5-'+b+'-')]
        require(len(r) == 1200, 'batch_size')
        batches[b] = dict(assigned=1200, completed=1200, scored=1200, unscored=0,
                          model_usage={}, means={k: round(sum(i[k] for i in r)/1200,10) for k in SCORE_KEYS})
    return batches


def receipt(rows, samples, stats):
    lock = (ROOT/'PROTOCOL.sha256').read_text().split()[0]
    require(digest((ROOT/'PROTOCOL.md').read_bytes()) == lock, 'protocol')
    return dict(protocol_sha256=lock, inspect_ai='0.3.299', sample_count=N,
                comparisons=N*len(CANDS), input_sha256=digest(canonical(rows).encode()),
                samples_sha256=digest(samples.read_bytes()), batches=stats)


def verify_native(rows, folder):
    expected = reference(rows)
    samples = folder/'samples.csv'
    with samples.open('r', encoding='utf8', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        require(tuple(reader.fieldnames or []) == SAMPLE_FIELDS, 'sample_header')
        for observed, ref in zip(reader,expected,strict=True):
            require(observed == {k:str(v) for k,v in ref.items()}, 'sample_disagreement')
    artifact = json.loads((folder/'inspect.json').read_text(encoding='utf8'))
    require(canonical(artifact) == canonical(receipt(rows, samples, summary(expected))), 'receipt')


def decide(rows, arm, batch, rule):
    require(batch in SPLITS and arm in CANDS and rule in RULES, 'requested_condition')
    es = episodes(batch)
    z = dict(arm=arm, batch=batch, rule=rule, n=len(es), critical=sum(e < 1800 for e in es),
             mandatory=0, old_missed=0, missed=0, old_done=0, done=0, valid=0,
             lost_A=0, lost_B=0, saved=0, affected=0)
    for e in es:
        x,y = rows[e]['old'],rows[e][arm]
        before, after = set(x['missed']), set(y['missed'])
        new = after - before
        z['affected'] += int(bool(new))
        z['mandatory'] += len(y['mandatory'])
        z['old_missed'] += len(before)
        z['missed'] += len(after)
        z['old_done'] += x['done']
        z['done'] += y['done']
        z['valid'] += y['valid']
        z['saved'] += len(before-after)
        for token in new:
            z['lost_'+token[0]] += 1
    require(z['missed'] == z['old_missed'] + z['lost_A'] + z['lost_B'] - z['saved'], 'accounting')
    why = []
    if z['missed'] >= z['old_missed']:
        why.append('no_strict_gain')
    if 100*z['done'] < 98*z['old_done']:
        why.append('throughput')
    if rule == 'strict' and z['affected']:
        why.append('new_mandatory_miss')
    return dict(**z, status='BLOCK' if why else 'PASS', reason='+'.join(why))


def main(source, folder, batch, arm, rule):
    try:
        rows = load(Path(source))
        verify_native(rows, Path(folder))
        result = decide(rows,arm,batch,rule)
    except (ValueError,OSError,TypeError,KeyError,csv.Error) as exc:
        print(canonical(dict(status='INVALID', reason=str(exc))))
        return 2
    print(canonical(result))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
