"""Build the L5K downloads, all 15 public tables and the interactive report data."""
import csv
import json
from pathlib import Path
from shutil import copyfile
from build_l5k_archive import build

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'l5k' / 'results'
SITE = ROOT.parent / 'docs' / 'l5k'
LENGTHS = dict(panels=60, counts=120, models=20, primary_trials=1008,
               by_card=2240, certificate=40, bounds=40, curves=240,
               plain_slots=167, examples_slots=152, queues=1914, policies=40,
               crossfit=8, uniform_pair=4, construction=12)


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

    panels = {}
    for r in rows('counts'):
        if r['arm'] == 'HP':
            continue
        group = panels.setdefault(r['mode'] + '|' + r['panel'], {})
        group[r['arm'] + r['valid']] = [int(r['n' + str(i)]) for i in range(4)]
    for r in rows('certificate'):
        if r['valid'] == '0':
            group = panels[r['mode'] + '|' + r['panel']]
            group['pairs'] = [int(r[k]) for k in 'n a b c ab ac bc'.split()]
            assert [group[a + '0'][3] for a in ('even', 'odd')] == [
                int(r['observed_even']), int(r['observed_odd'])]
    assert len(panels) == 20
    for group in panels.values():
        assert len(group['pairs']) == 7
        for label in '01':
            e, o = [group[arm + label] for arm in ('even', 'odd')]
            assert sum(e) == sum(o) == 112
            assert sum(e[1:3]) == sum(o[1:3])
            assert e[2] + 3*e[3] == o[2] + 3*o[3]
    changed = [k for k, g in panels.items() if g['even0'][3] != g['odd0'][3]]
    assert changed == ['plain|05+SmolLM2+Phi']
    primary = panels[changed[0]]
    assert primary['even0'] == [28, 4, 80, 0] and primary['odd0'] == [2, 82, 2, 26]
    assert primary['even1'] == primary['odd1'] == [0, 26, 56, 30]
    assert primary['pairs'] == [112, 56, 56, 52, 28, 26, 26]
    assert len({r['uid'] for r in rows('primary_trials')}) == 28
    (SITE / 'trace-data.js').write_text(
        'window.L5K = ' + json.dumps(panels, separators=(',', ':')) + ';\n',
        encoding='utf-8')
    page = (SITE / 'index.html').read_text(encoding='utf-8')
    assert all(f'href="./results/{name}.csv"' in page for name in LENGTHS)
    if digest not in page:
        raise ValueError('Update the archive digest on the L5K page.')
    print('Verified 15 tables, 20 panel and prompt combinations and 28 case families.')


if __name__ == '__main__':
    main()
