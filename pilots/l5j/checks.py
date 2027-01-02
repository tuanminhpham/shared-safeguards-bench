"""Check the published counts and witnesses using only the standard library."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

from certificate import audit_case


def verify(root):
    def rows(name):
        with (root / (name + '.csv')).open(encoding='utf-8', newline='') as source:
            yield from csv.DictReader(source)

    # Count the actual workloads, including the shared seeds across the two panels.
    categories = defaultdict(Counter)
    flagged = defaultdict(set)
    seen = defaultdict(set)
    for r in rows('triads'):
        key = r['last'], r['rule']
        seed = int(r['seed'])
        assert seed not in seen[key]
        seen[key].add(seed)
        assert len(r['types']) == len(r['endorsement_masks']) == 24
        assert set(r['types']) <= set('ABCXN')
        for letter in 'ABC':
            assert int(r['load_' + letter]) == r['types'].count(letter) + r['types'].count('X')
        categories[key][r['diagnostic']] += 1
        if r['diagnostic'] == 'pairs_only':
            flagged[key].add(seed)
            assert r['early_bit'] == '1'
    for seeds in seen.values():
        assert seeds == set(range(324000, 326592))
    assert len(seen) == 4
    hits = flagged['SmolLM2', 'match']
    assert len(hits) == 28 and hits == flagged['8', 'match']
    assert all((n // 3) % 3 == 0 for n in hits)
    assert 324054 in hits
    for r in rows('triad_summary'):
        if (r['H'], r['E']) == ('12', '8'):
            counts = categories[r['last'], r['rule']]
            assert all(counts[name] == int(r[name]) for name in
                       ('overload', 'pair_fails', 'pairs_only', 'guaranteed'))
            if r['rule'] == 'rubric':
                assert counts['pairs_only'] == 0
    print('Verified four panels, 2,592 workloads each and the same 28 pairwise exceptions.')

    # A seven-check prefix can be completed after a truthful answer to "Is it A?"
    case = json.loads((root / '324054.json').read_text())
    req = {k: set(v) for k, v in case['review_if'].items()}
    assert tuple(len(req[k]) for k in 'ABC') == (8, 6, 7)
    assert len(set.union(*req.values())) == 21
    answer = audit_case(case)
    assert all(answer['pairs'].values()) and answer['without_early_message'] is None
    assert answer['minimum_message_values'] == 2
    prefix = {'r01', 'r04', 'r07', 'r08', 'r11', 'r06', 'r09'}
    for scope, required in req.items():
        early = prefix | ({'r10'} if scope == 'A' else {'r12'})
        assert len(early) == case['early'] and len(required - early) <= case['late']
    print('Verified the adaptive schedule for workload 324054.')

    # Recompute the fixed, two-card comparison without using the summary.
    eligible = 0
    restored = []
    for r in rows('holdout'):
        if (r['panel'], r['rule'], r['eligible']) != ('mix', 'match', '1'):
            continue
        eligible += 1
        assert (r['oldA'], r['oldB']) == (r['newA'], r['newB'])
        def possible(types):
            # H=14 with seven early slots. First check records needed in both cases.
            shared = min(types.count('C'), 7)
            needed = sum(max(0, types.count(k) + types.count('C') - shared - 7) for k in 'AB')
            return shared + needed <= 7
        old, new = possible(r['before']), possible(r['after'])
        assert not old or new
        if new and not old:
            restored.append(int(r['seed']))
    assert (eligible, len(restored)) == (261, 119) and 216027 in restored
    print('Verified 261 eligible display pairs, 119 gains and zero losses.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled.')
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'results')
