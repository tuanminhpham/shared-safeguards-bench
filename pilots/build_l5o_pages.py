"""Verify the numeric evidence and rebuild the L5O explorer, downloads and data."""
import csv
import json
from pathlib import Path
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from build_l5o_archive import build

SOURCE = Path(__file__).resolve().parent / 'l5o'
SITE = SOURCE.parents[1] / 'docs' / 'l5o'
TABLES = {
    'paired.csv': ('outputs/paired.csv', 9),
    'by_batch.csv': ('outputs/by_batch.csv', 3),
    'test_probe.csv': ('outputs/test_probe.csv', 1800),
    'histograms.csv': ('outputs/histograms.csv', 1800),
    'example.csv': ('outputs/example.csv', 12),
    'evidence.csv': ('outputs/evidence.csv', 3),
    'test_roster.csv': ('outputs/test_roster.csv', 2400),
    'capacity.csv': ('outputs/capacity.csv', 10),
    'compute.csv': ('outputs/compute.csv', 6),
    'profiles.csv': ('outputs/profiles.csv', 1540),
    'variants.csv': ('outputs/variants.csv', 15),
    'policies.csv': ('outputs/policies.csv', 21),
    'multi.csv': ('outputs/multi.csv', 2),
    'whole_parent.csv': ('outputs/whole_parent.csv', 21),
    'activity.csv': ('outputs/activity.csv', 23),
    'test_exceptions.csv': ('outputs/test_exceptions.csv', 471),
    'shadow_input.csv': ('outputs/shadow_input.csv', 16800),
    'decisions.csv': ('shadow/recorded/decisions.csv', 36),
    'changes.csv': ('shadow/recorded/changes.csv', 11069),
    'samples.csv': ('shadow/recorded/samples.csv', 2400),
    'controls.csv': ('shadow/recorded/controls.csv', 23),
    'metr_selection.csv': ('transfer/results/selection.csv', 2),
    'metr_summary.csv': ('transfer/results/summary.csv', 27),
    'metr_decisions.csv': ('transfer/results/decisions.csv', 10),
    'metr_rates.csv': ('transfer/results/rates.csv', 481),
    'metr_wave_receipts.csv': ('transfer/results/wave_receipts.csv', 19710),
    'dev_probe.csv': ('outputs/dev_probe.csv', 90),
    'dev_roster.csv': ('outputs/dev_roster.csv', 120),
    'dev_exceptions.csv': ('outputs/dev_exceptions.csv', 43),
    'test_lane0.csv': ('clock/test/lane0.csv', 24016),
    'test_lane1.csv': ('clock/test/lane1.csv', 24016),
    'test_lane2.csv': ('clock/test/lane2.csv', 24016),
    'dev_lane0.csv': ('clock/dev/lane0.csv', 1216),
    'dev_lane1.csv': ('clock/dev/lane1.csv', 1216),
    'dev_lane2.csv': ('clock/dev/lane2.csv', 1216),
}


def build_trace(source, site):
    """Cross-check all probe receipts against both schedules and emit paired clocks."""
    def rows(name):
        with (source / 'outputs' / name).open(encoding='utf8', newline='') as stream:
            return list(csv.DictReader(stream))

    reads = {}
    for lane in range(3):
        with (source / f'clock/test/lane{lane}.csv').open(encoding='utf8', newline='') as stream:
            for r in csv.DictReader(stream):
                if r['kind'] != 'probe':
                    continue
                key = (int(r['episode']), r['arm'], int(r['wave']))
                assert key not in reads and r['queue'].endswith('4')
                start, end, mask = map(int, r['snapshots'].split()[-1].split(':'))
                assert mask == 15 and int(r['bad']) == 16
                read, finish = int(r['read_start']), int(r['read_end'])
                used = int(bool(int(r['used']) & 16))
                assert (read <= end if used else start <= finish)
                reads[key] = (len(r['queue']) - 1, used, read, end, int(start <= finish and read <= end))
    assert len(reads) == 21600
    pairs, states = [], []
    for i, (r, h) in enumerate(zip(rows('test_probe.csv'), rows('histograms.csv'), strict=True)):
        w = int(r['wave'])
        assert i == int(r['episode']) == int(h['episode']) and w == int(h['wave'])
        pair = [w]
        for arm in ('old', 'new'):
            waves = [reads[i, arm, j] for j in range(6)]
            assert ''.join(str(x[0]) for x in waves) == h[arm]
            assert ''.join(str(x[1]) for x in waves) == r[arm + '_read']
            assert waves[w][1] == int(r[arm + '_H'])
            pair.append(waves)
        states.append((pair[1][w][1], pair[2][w][1]))
        pairs.append(pair)
    assert [states.count(k) for k in ((0, 0), (0, 1), (1, 0), (1, 1))] == [962, 357, 298, 183]
    assert [sum(w[1] for p in pairs for w in p[a]) for a in (1, 2)] == [2793, 2777]
    assert pairs[5][0] == 0 and states[5] == (0, 1)
    (site / 'trace-data.js').write_text(
        'window.l5oRecords = ' + json.dumps(pairs, separators=(',', ':')) + ';\n', encoding='utf8')


def main():
    if not __debug__:
        raise SystemExit('Use Python with assertions enabled.')
    digest = build()
    target = SITE / 'results'
    target.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        tmp_file = Path(tmp) / 'L5O_Explorer.html'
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

    assert sum(int(r['scored']) for r in tables['compute.csv']) == 2640
    assert sum(int(r['trials']) for r in tables['activity.csv']) == 72000
    assert len({r['episode'] for r in tables['test_probe.csv']}) == 1800
    build_trace(SOURCE, SITE)
    pairs = {r['metric']: r for r in tables['paired.csv']}
    assert abs(float(pairs['D']['estimate']) - (59/18 + 16/108)) < 1e-6
    policies = {r['arm']: r for r in tables['policies.csv'] if r['fan'] == '4'}
    assert len(policies) == 7
    decisions = {(r['arm'], r['batch'], r['rule']): r for r in tables['decisions.csv']}
    for arm, row in policies.items():
        if arm == 'old':
            continue
        for batch in ('1', '2', 'all'):
            a = decisions[arm, batch, 'aggregate']
            s = decisions[arm, batch, 'strict']
            assert (a['status'] == 'PASS') == (arm in ('first', 'rule'))
            assert s['status'] == 'BLOCK' and s['advanced'] == '0'
            if batch == 'all':
                assert s['missed'] == row['miss'] and s['done'] == row['done']
                assert int(s['old_missed']) - int(s['saved']) + int(s['lost_A']) + int(s['lost_B']) == int(s['missed'])
    first = policies['first']
    assert int(first['lost_A']) + int(first['lost_B']) == 380
    assert first['miss'] == '3160' and policies['old']['miss'] == '3640'
    assert policies['selective']['done'] == '9611' and policies['closed']['done'] == '0'
    assert all(r['expected'] == r['observed'] for r in tables['controls.csv'])
    assert [r['newly_missed'] for r in tables['metr_decisions.csv'] if r['arm'] == 'rule'] == ['314', '399']
    page = (SITE / 'index.html').read_text(encoding='utf8')
    assert digest in page and all(f'href="./results/{name}"' in page for name in TABLES)
    print('Verified 35 tables, 1,800 paired drills, 2,640 local scores and 72,000 measured trials.')


if __name__ == '__main__':
    main()
