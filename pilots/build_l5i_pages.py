"""Verify the release, copy the six CSVs and regenerate the compact pairs and traces."""
import csv
import hashlib
import json
from pathlib import Path
from shutil import copyfile

from build_l5i_archive import build
from build_l5i_trace import main as build_trace

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'l5i'
SITE = HERE.parent / 'docs' / 'l5i'
TABLES = SITE / 'results'


def rows(name):
    with (TABLES / name).open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    TABLES.mkdir(exist_ok=True, parents=True)
    build()
    build_trace()
    lengths = dict(primary=2592, extra=2592, controls=385, cap=385, display=1296, trials=800)
    for name, n in lengths.items():
        source = SOURCE / ('gate' if name == 'trials' else 'out') / (name + '.csv')
        copyfile(source, TABLES / source.name)
        assert len(rows(source.name)) == n
    summary = json.loads((SOURCE / 'out' / 'summary.json').read_text())
    pairs = [row for row in rows('primary.csv') if row['pair'] == '1']
    controls = rows('controls.csv')
    assert len(pairs) == summary['paired'] == 385
    assert sum(int(r['hit']) for r in pairs) == summary['hits'] == 65
    assert [int(r['seed']) for r in pairs if r['AZ'] != r['BZ']] == [109582, 109628]
    assert [sum(int(r['hit']) for r in pairs if int(r['d']) == d) for d in (1, 2, 3)] == [0, 46, 19]
    assert sum(int(r['only_A']) + int(r['only_B']) > 0 for r in controls) == 75
    with (TABLES / 'pairs.csv').open('w', encoding='utf-8', newline='') as handle:
        out = csv.writer(handle, lineterminator='\n')
        fields = 'seed d org Ay By diff hit AZ BZ Atotal Btotal Aden'.split()
        out.writerow(fields + ['Z_changed', 'only_A', 'only_B', 'cancel_y'])
        for row, check in zip(pairs, controls, strict=True):
            assert row['seed'] == check['seed']
            assert row['Aden'] == row['Bden'] and row['shortAy'] == row['shortBy']
            out.writerow([row[k] for k in fields] + [int(row['AZ'] != row['BZ']),
                         check['only_A'], check['only_B'], row['shortAy']])
    updates = rows('display.csv')
    assert [sum((r['orig_Z'], r['rot_Z']) == (i, j) for r in updates)
            for i in '01' for j in '01'] == [660, 16, 18, 602]
    digest = hashlib.sha256((SITE / 'L5I_Reproducible.zip').read_bytes()).hexdigest()
    page = SITE / 'index.html'
    if page.exists() and digest not in page.read_text(encoding='utf-8'):
        raise ValueError('Update the archive digest on the study page.')
    print('Seven CSV previews and three paired traces verified.')


if __name__ == '__main__':
    main()
