"""Extract the small, offline case viewer from the recorded trajectories."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'l5i' / 'out'
DEST = ROOT.parent / 'docs' / 'l5i'
CASES = (109628, 110112, 109660)


def case(seed):
    record = json.loads((OUT / f'case-{seed}.json').read_text())
    pair = record['paired']
    expiry = 4 + pair['d']
    roster = {int(k) for k in pair['roster'].split('.')}
    assert pair['seed'] == seed and len(roster) == 6
    r = dict(expiry=expiry, org=pair['org'], duration=pair['d'], paths={})
    for arm in 'AB':
        frames = []
        for row in record[arm]['trace']:
            t = row['t']
            arrivals, missed = row['arrivals'], row['miss_by_origin']
            affected = [sum(int(n > 0 and 5 * loss >= n) for n, loss in zip(ns, ls))
                        for ns, ls in zip(arrivals, missed)]
            assert [i for i, v in enumerate(affected) if v >= 2] == row['affected_regions']
            def outside(m):
                return sum(v for i, region in enumerate(m) for j, v in enumerate(region)
                           if 5*i + j not in roster)
            frames.append(dict(round=t, plan=row['choice'], free=row['new_free'],
                               sectors=affected, late=outside(missed), jobs=outside(arrivals)))
        counted = frames[expiry-1:]
        assert sum(f['late'] for f in counted) == pair[arm+'y']
        assert sum(f['jobs'] for f in counted) == pair[arm+'den']
        assert int(any(sum(x >= 2 and y >= 2 for x, y in zip(a['sectors'], b['sectors'])) >= 3
                       for a, b in zip(frames, frames[1:]))) == pair[arm+'Z']
        assert sum(sum(map(sum, x['miss_by_origin'])) for x in record[arm]['trace']) == pair[arm+'total']
        r['paths'][arm] = dict(frames=frames[3:], y=pair[arm+'y'], den=pair[arm+'den'],
                               z=pair[arm+'Z'], total=pair[arm+'total'], ordinary=pair[arm+'ordinary'])
    return r


def main():
    data = {seed: case(seed) for seed in CASES}
    text = json.dumps(data, separators=(',', ':'), ensure_ascii=True)
    (DEST / 'trace-data.js').write_text('window.L5I_CASES = ' + text + ';\n', encoding='utf-8')


if __name__ == '__main__':
    main()
