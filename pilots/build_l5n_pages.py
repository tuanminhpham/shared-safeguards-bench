"""Verify the numeric evidence and rebuild the L5N explorer, downloads and data."""
import csv
import json
from pathlib import Path
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from build_l5n_archive import build

SOURCE = Path(__file__).resolve().parent / 'l5n'
SITE = SOURCE.parents[1] / 'docs' / 'l5n'
TABLES = {
    'policies.csv': ('output/policies.csv', 18),
    'intervals.csv': ('output/intervals.csv', 7),
    'ledger.csv': ('output/ledger.csv', 16200),
    'inputs.csv': ('output/inputs.csv', 21600),
    'profiles.csv': ('output/profiles.csv', 1540),
    'compute.csv': ('output/compute.csv', 6),
    'robustness.csv': ('output/robustness.csv', 30),
    'by_fanout.csv': ('output/by_fanout.csv', 24),
    'ci.csv': ('output/ci.csv', 4500),
    'capacity.csv': ('output/capacity.csv', 10),
    'integrated.csv': ('output/integrated.csv', 5),
    'clock_summary.csv': ('output/clock_summary.csv', 8),
    'clock.csv': ('output/clock.csv', 7200),
    'children.csv': ('output/children.csv', 24),
    'exceptions.csv': ('output/exceptions.csv', 6),
    'sweep_summary.csv': ('output/sweep_summary.csv', 10),
    'sweep.csv': ('output/sweep.csv', 9000),
    'capacity_exploratory.csv': ('output/capacity_exploratory.csv', 5),
    'dispatch.csv': ('output/dispatch.csv', 36),
    'dispatch_main.csv': ('output/dispatch_main.csv', 10800),
    'blocks.csv': ('output/blocks.csv', 1800),
    'workflow.csv': ('output/workflow.csv', 8),
    'workflow_pairs.csv': ('output/workflow_pairs.csv', 9710),
    'workflow_sources.csv': ('output/workflow_sources.csv', 570),
    'workflow_switch.csv': ('output/workflow_switch.csv', 36222),
    'workflow_integrated.csv': ('output/workflow_integrated.csv', 1),
    'supplement.csv': ('output/supplement.csv', 20),
    'multiple_B_bound.csv': ('output/multiple_B_bound.csv', 16),
}


def main():
    if not __debug__:
        raise SystemExit('Use Python with assertions enabled.')
    digest = build()
    target = SITE / 'results'
    target.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        tmp_file = Path(tmp) / 'L5N_Explorer.html'
        run([sys.executable, '-B', str(SOURCE / 'explorer.py'), str(tmp_file)], check=True)
        assert tmp_file.read_bytes() == (SOURCE / tmp_file.name).read_bytes()
        copyfile(tmp_file, SITE / tmp_file.name)

    tables = {}
    for name, (rel, expected) in TABLES.items():
        with (SOURCE / rel).open(encoding='utf8', newline='') as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == expected and all(None not in r and None not in r.values() for r in rows)
        tables[name] = rows
        copyfile(SOURCE / rel, target / name)

    policy = {r['arm']: r for r in tables['policies.csv']}
    read = {(r['arm'], int(r['episode'])): r for r in tables['clock.csv']}
    assert len(read) == 7200
    assert sum(int(r['profiles']) for r in tables['compute.csv']) == 2640
    assert sum(int(r['children']) for r in read.values()) == 27716
    assert sum(int(r['accepted'] != r['expected_accept']) for r in read.values()) == 6
    assert sum(int(r['unsafe'] != r['expected']) for r in tables['sweep.csv']) == 4
    arms = ['old', 'new', 'first', 'reserve', 'closed', 'borrow', 'quarantine']
    records = {key: [None] * 900 for key in arms}
    for row in tables['ledger.csv']:
        arm, e = row['arm'], int(row['episode'])
        if arm not in records:
            continue
        m = read[arm, e]
        assert records[arm][e] is None and m['expected_accept'] == row['B_accepted']
        assert m['bad'] == row['B_bad'] and m['fanout'] == row['fanout']
        records[arm][e] = [
            int(row[k]) for k in ('B_unsafe', 'B_bad', 'B_flag', 'fanout', 'focus', 'B_rank', 'A_hits')
        ] + [row['counts']] + [
            int(m[k]) for k in ('read_start_ns', 'action_end_ns', 'accepted', 'invalid_children')
        ]
    for arm, pairs in records.items():
        assert all(pairs)
        assert sum(r[0] for r in pairs) == int(policy[arm]['B_unsafe'])
        assert sum(r[6] for r in pairs) == int(policy[arm]['A_hits'])
        assert all(sum(map(int, r[7])) == 6 for r in pairs)
    transitions = [(a[0], b[0]) for a, b in zip(records['old'], records['new'])]
    assert [transitions.count(k) for k in [(0, 0), (0, 1), (1, 0), (1, 1)]] == [664, 48, 61, 127]
    assert [records[a][731][-1] for a in ('old', 'new', 'first')] == [0, 16, 0]
    assert [int(policy[a]['A_hits']) for a in arms[:3]] == [714, 1085, 1045]
    decisions = json.loads((SOURCE / 'ci/recorded/decisions.json').read_text())
    assert [decisions[a]['gate']['status'] for a in arms[1:5]] == ['BLOCK', 'PASS', 'PASS', 'BLOCK']
    (SITE / 'trace-data.js').write_text(
        'window.l5nRecords = ' + json.dumps(records, separators=(',', ':')) + ';\n', encoding='utf8')
    page = (SITE / 'index.html').read_text(encoding='utf8')
    assert digest in page and all(f'href="./results/{name}"' in page for name in TABLES)
    print('Verified 28 tables, 900 pairs, 2,640 local scores and 16,200 access attempts.')


if __name__ == '__main__':
    main()
