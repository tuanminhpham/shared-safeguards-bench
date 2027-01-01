"""Regenerate the two offline examples for the L5H handover explorer."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pilots' / 'l5h'))
from example import example


def snapshot(seed, epoch):
    data = example(seed, epoch)
    cap = data['free'][0][0][0]
    trials = data['cases']
    floor = min(data[policy]['completed'] for policy in ('normal', 'trusted'))
    compact = []
    for i, row in enumerate(trials):
        assert i == row['mask']
        plan = row['attempt']
        # In these two examples only, this one axis suffices to explain every rejection.
        assert plan['legal'] == (plan['capacity'][0] <= cap)
        usable = [t for t in trials if (t['mask'] & i) == i and t['attempt']['legal']
                  and t['attempt']['completed'] >= floor]
        extra = min(usable, key=lambda t: (len(t['offices']), t['mask']))['mask']
        assert (i == extra) == bool(plan['legal'])
        compact.append({
            'p': plan['capacity'][0], 'done': plan['completed'], 'extend': extra,
            **{kind: [row[kind]['completed'], row[kind]['actions']]
               for kind in ('fixed', 'flexible')}
        })
    return {
        'round': epoch, 'cap': cap, 'due': sum(data['due']),
        'normal': data['normal']['actions'], 'fallback': data['trusted']['actions'],
        'cases': compact,
    }


def main():
    data = {90359: snapshot(90359, 6), 92183: snapshot(92183, 9)}
    assert data[90359]['cases'][36]['extend'] == 44
    assert data[92183]['cases'][46]['extend'] == 47
    target = ROOT / 'docs' / 'l5h' / 'trace-data.js'
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text('window.L5H_TRACE=' + json.dumps(data, separators=(',', ':')) + ';\n',
                      encoding='utf-8')
    print('Built two traces of 64 handovers each.')


if __name__ == '__main__':
    main()
