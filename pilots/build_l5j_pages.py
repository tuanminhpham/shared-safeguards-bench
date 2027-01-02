"""Build the two L5J downloads and browser data from a checked source manifest."""
import csv
import json
from pathlib import Path
from shutil import copyfile

from build_l5j_archive import build

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'l5j' / 'results'
SITE = ROOT.parent / 'docs' / 'l5j'
LENGTHS = dict(triad_summary=12, triads=10368, triad_grid=1300, tradeoffs=48,
               summary=8, workloads=20736, grid=2600, perfect_control=2592,
               rotation_summary=4, rotations=1176, rotation_grid=1300,
               holdout_summary=4, holdout=10368, holdout_grid=1300)


def rows(name):
    with (SOURCE / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions to check the published results.')
    digest = build()
    tables = SITE / 'results'
    tables.mkdir(exist_ok=True)
    for name, expected in LENGTHS.items():
        assert sum(1 for row in rows(name)) == expected
        copyfile(SOURCE / (name + '.csv'), tables / (name + '.csv'))
    case = json.loads((SOURCE / '324054.json').read_text(encoding='utf-8'))
    assert (case['early'], case['late']) == (8, 4)
    sets = case['review_if']
    assert [len(sets[k]) for k in 'ABC'] == [8, 6, 7]
    assert len(set().union(*sets.values())) == 21
    exceptions = {k: set() for k in ('SmolLM2', '8')}
    for row in rows('triads'):
        if row['diagnostic'] == 'pairs_only':
            assert row['rule'] == 'match'
            exceptions[row['last']].add(int(row['seed']))
    assert exceptions['8'] == exceptions['SmolLM2']
    assert 324054 in exceptions['8'] and len(exceptions['8']) == 28
    counts = [0, 0, 0, 0]
    for row in rows('holdout'):
        if (row['panel'], row['rule']) != ('mix', 'match'):
            continue
        def feasible(prefix, key):
            return (max(int(row[prefix + k]) for k in 'AB') <= 14 and
                    int(row[key]) <= 21)
        delta = int(feasible('new', 'newUnion')) - int(feasible('old', 'union'))
        if delta:
            counts[int(delta < 0)] += 1
            counts[2 + int(delta < 0)] += int(row['eligible'])
    assert counts == [188, 1, 119, 0]
    timing = [{k: (v if k in ('third', 'rule') else int(v))
               for k, v in row.items() if not k.startswith('latest_')}
              for row in rows('tradeoffs')]
    payload = dict(case=case, timing=timing)
    (SITE / 'trace-data.js').write_text(
        'window.L5J = ' + json.dumps(payload, separators=(',', ':')) + ';\n',
        encoding='utf-8')
    page = (SITE / 'index.html').read_text(encoding='utf-8')
    assert all(f'href="./results/{name}.csv"' in page for name in LENGTHS)
    if digest not in page:
        raise ValueError('Update the archive digest on the L5J page.')
    print('Verified 14 tables, the example schedule inputs and 48 timing rows.')


if __name__ == '__main__':
    main()
