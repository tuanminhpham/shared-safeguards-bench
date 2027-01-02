"""Rebuild the L5L archive, guide, table previews and interactive comparisons."""
import csv
import json
from pathlib import Path
from shutil import copyfile
import sys

from build_l5l_archive import build

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'l5l'
SITE = ROOT.parent / 'docs' / 'l5l'
LENGTHS = dict(primary=5, cases=1030, triage=16, sensitivity=10, transfer=396,
               trios=2024, local=4, faith_results=15, robustness=4, simulation=4,
               macro=396, macro_exact=8, gate_means=16, gates=32, decisions75=1584,
               tie_gates=8, tie_limits=396, joint_witnesses=8, first_mask=102,
               recovery=64, priority=160, expected=6, swaps=9)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions to check the published results.')
    digest = build()
    dest = SITE / 'results'
    dest.mkdir(exist_ok=True)
    tables = {}
    for name, length in LENGTHS.items():
        folder = 'integration' if name in ('expected', 'swaps') else 'results'
        path = SOURCE / folder / (name + '.csv')
        with path.open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == length and all(None not in r for r in rows)
        tables[name] = rows
        copyfile(path, dest / path.name)
    from importlib.util import spec_from_file_location, module_from_spec
    sys.path.insert(0, str(SOURCE))
    spec = spec_from_file_location('l5l_explorer', SOURCE / 'explorer.py')
    explorer = module_from_spec(spec)
    spec.loader.exec_module(explorer)
    records = explorer.data()
    for (model, protocol, blocks), row in zip(records, tables['transfer'], strict=True):
        assert (model, protocol) == (row['model'], row['protocol'])
        n = sum(sum(group) for block in blocks for group in block)
        hits = sum(single + 2*both for block in blocks for _, single, both in block)
        assert n == 1030 and abs(50*hits/n - float(row['full'])) < 1e-7
    assert sum(float(row['delta_pp']) > 0 for row in tables['transfer']) == 388
    assert sum(int(row['improves']) for row in tables['tie_limits']) == 324
    assert all(r['assigned'] == r['scored'] == '928' for r in tables['swaps'])
    assert [r['display_ge_75'] for r in tables['swaps'] if r['protocol'] == 'arena_hard'] == ['0','1','0']
    priority = [[r[k] for k in ('sample','policy','labels','threshold')] +
                [float(r[k]) for k in ('passes','failures','deferred')] for r in tables['priority']]
    (SITE / 'trace-data.js').write_text(
        'window.L5L = ' + json.dumps(records, separators=(',', ':')) + ';\n' +
        'window.L5LAudit = ' + json.dumps(priority, separators=(',', ':')) + ';\n',
        encoding='utf-8')
    page = (SITE / 'index.html').read_text(encoding='utf-8')
    assert all(f'href="./results/{name}.csv"' in page for name in LENGTHS)
    if digest not in page:
        raise ValueError('Update the archive digest on the L5L page.')
    print('Verified 23 tables and 396 judge configurations.')


if __name__ == '__main__':
    main()
