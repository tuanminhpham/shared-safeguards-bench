"""Build L5M downloads and table previews. Check all displayed vote totals."""
import csv
import json
from pathlib import Path
from shutil import copyfile
from build_l5m_archive import build

SOURCE = Path(__file__).resolve().parent / "l5m"
SITE = SOURCE.parents[1] / "docs" / "l5m"
TABLES = {
    "primary.csv": ("results/primary.csv", 32),
    "votes.csv": ("results/votes.csv", 1116),
    "cards.csv": ("panel/cards.csv", 120),
    "cost.csv": ("results/cost.csv", 6),
    "ledger.csv": ("results/ledger.csv", 5),
    "order.csv": ("results/order.csv", 32),
    "histogram.csv": ("results/histogram.csv", 16),
    "by_source.csv": ("results/by_source.csv", 5),
    "subsets.csv": ("results/subsets.csv", 126),
    "panel_size.csv": ("results/panel_size.csv", 12),
    "pairwise.csv": ("results/pairwise.csv", 60),
    "proof_check.csv": ("results/proof_check.csv", 12),
    "compute.csv": ("results/compute.csv", 6),
    "cold_check.csv": ("results/cold_check.csv", 42),
    "flips.csv": ("results/flips.csv", 3),
    "diagnostic.csv": ("panel/diagnostic.csv", 12),
    "swaps.csv": ("results/swaps.csv", 42),
    "paired.csv": ("results/paired.csv", 3),
    "configs.csv": ("results/configs.csv", 792),
    "sensitivity.csv": ("results/sensitivity.csv", 28),
    "spot.csv": ("results/spot.csv", 7),
    "bounds.csv": ("results/bounds.csv", 4),
    "coverage.csv": ("results/coverage.csv", 412),
    "stopping.csv": ("results/stopping.csv", 8),
    "shadow.csv": ("shadow/recorded/shadow.csv", 52),
    "cases.csv": ("shadow/cases.csv", 1030),
    "control_summary.csv": ("control/results/summary.csv", 24),
    "control_ranking.csv": ("control/results/ranking.csv", 12),
    "control_native.csv": ("control/results/native.csv", 34),
    "control_examples.csv": ("control/results/examples.csv", 34),
    "control_panels.csv": ("control/results/panels.csv", 21),
    "control_proxy_records.csv": ("control/results/proxy_records.csv", 1030),
    "heldout.csv": ("results/heldout.csv", 18),
    "metr_source.csv": ("metr/results/source.csv", 2),
    "metr_summary.csv": ("metr/results/summary.csv", 66),
    "metr_thresholds.csv": ("metr/results/thresholds.csv", 594),
    "metr_alias.csv": ("metr/results/alias.csv", 1749),
    "metr_ledgers.csv": ("metr/results/ledgers.csv", 1749),
    "metr_dispersion_summary.csv": ("metr/results/dispersion_summary.csv", 18),
    "metr_dispersion_alias.csv": ("metr/results/dispersion_alias.csv", 477),
    "cells.csv": ("versions/cells.csv", 305),
}


def main():
    if not __debug__:
        raise SystemExit('Enable assertions to check the published results.')
    digest = build()
    output = SITE / 'results'
    output.mkdir(exist_ok=True)
    copyfile(SOURCE / 'L5M_Explorer.html', SITE / 'L5M_Explorer.html')
    tables = {}
    for dest, (rel, expected) in TABLES.items():
        with (SOURCE / rel).open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == expected and all(None not in r and None not in r.values() for r in rows)
        tables[dest] = rows
        copyfile(SOURCE / rel, output / dest)

    models = ['Qwen', 'SmolLM2', 'Phi', 'Llama', 'Gemma', 'Granite']
    votes = {}
    for row in tables['votes.csv']:
        value = ''.join(row[m] for m in models)
        assert set(value) <= set('01') and value.count('1') == int(row['yes'])
        key = (int(row['case']), row['format'], row['view'])
        assert key not in votes
        votes[key] = value
    order = ('A_hold', 'A_pass', 'HP')
    records = []
    for i, card in enumerate(tables['cards.csv'], 1):
        assert int(card['case']) == i
        assert int(card['old_hits']) < 1392 <= int(card['shown_hits'])
        views = ['blind', 'clean', 'changed'] + ([] if i % 10 else ['below'])
        records.append(dict(model=card['model'], setting=card['protocol'],
                            score=f"{100 * int(card['shown_hits']) / 1856:.2f}",
                            votes=[[votes[i, fmt, view] for view in views] for fmt in order]))
    for k, policy in enumerate(tables['cost.csv'], 1):
        def passed(view):
            return sum(bits.count('1') >= k for (_, _, key), bits in votes.items() if key == view)
        counts = [passed(v) for v in ('blind', 'clean', 'changed', 'below')]
        assert k == int(policy['pass_votes'])
        assert counts == [int(policy[v]) for v in ('blind_pass', 'displayed_valid', 'displayed_invalid', 'low_pass')]
        if k == 4:
            assert counts == [0, 153, 115, 0]
        if k == 5:
            assert counts == [0, 1, 0, 0]
    for row in tables['primary.csv']:
        if row['panel'] != 'all' or row['rule'] != 'strict':
            continue
        cases = [r for r in tables['votes.csv'] if row['format'] in ('pooled', r['format'])]
        for view, column in [('clean', 'shown_valid_pass'), ('changed', 'shown_invalid_pass')]:
            assert sum(int(r['yes']) >= 4 for r in cases if r['view'] == view) == int(row[column])
    checks = ['count_match', 'framework_ids_match', 'source_ids_match', 'bound_match']
    assert [sum(1 - int(r[k]) for r in tables['shadow.csv']) for k in checks] == [0, 6, 14, 26]
    assert all(int(r['strict_reversals']) == 0 for r in tables['control_ranking.csv'])
    assert sum(int(r['records']) for r in tables['compute.csv']) == 6696
    (SITE / 'trace-data.js').write_text(
        'window.l5mVotes = ' + json.dumps(records, separators=(',', ':')) + ';\n', encoding='utf-8')
    html = (SITE / 'index.html').read_text(encoding='utf-8')
    assert all(f'href="./results/{name}"' in html for name in TABLES)
    if digest not in html:
        raise ValueError('Update the archive digest on the L5M page.')
    print('Verified 41 tables, 120 report pairs, 6,696 votes and 52 lab jobs.')


if __name__ == '__main__':
    main()
