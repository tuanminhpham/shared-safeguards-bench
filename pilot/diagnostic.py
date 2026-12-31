"""Exploratory serial-service estimate for burst schedules and robustness on locked attempts."""
from statistics import median, mean
import sys
from collections import Counter, defaultdict
from pathlib import Path
from score import read, write, t
from evaluate import groups, lab


def review(src, out):
    results = []
    checks = []
    for sub in ('runs/core', 'sync'):
        cal = read(src / sub / 'calibration.csv')
        measurements = read(src / sub / 'events.csv')
        for replica in ('1', '2', '3') if sub == 'runs/core' else ('1', '2'):

            def filt(rr):
                return [x for x in rr if x['repeat'] == replica and x['policy'] == 'all' and (x['pattern'] == 'burst')]
            observed = filt(measurements)

            def ranked(rr):
                return [sorted(g, key=lambda x: t(x, 'enqueue')) for g in groups(rr, 'group').values()]
            cg = ranked(filt(cal))
            assert len(cg) == 6
            duration = [median((t(g[i], 'service_end') - t(g[i], 'service_start') for g in cg)) for i in range(8)]
            wait = [median((t(g[i], 'service_start') - max(t(g[i],
                    'enqueue'), t(g[i - 1], 'service_end') if i else 0) for g in cg)) for i in range(8)]
            assert min(wait) >= 0
            simple = median((t(r, 'service_end') - t(r, 'service_start') for g in cg for r in g))
            for g in ranked(observed):
                row = dict(dataset=sub, repeat=replica, model=g[0]['model'],
                        block=g[0]['block'], group=g[0]['group'])
                for version in ['constant', 'position_and_gap']:
                    clock = 0
                    pred = 0
                    truth = 0
                    per = 0
                    for i, x in enumerate(g):
                        eligible = x['flag'] == '1' and lab[x['case_id']]['provisional'] == 'deny'
                        clock = max(t(x, 'enqueue'), clock) + (simple if version == 'constant' else duration[i] + wait[i])
                        if eligible:
                            pred += clock < t(x, 'publish_attempt')
                            truth += x['reason'] == 'stop'
                            per += (clock < t(x, 'publish_attempt')) != (x['reason'] == 'stop')
                    results.append(dict(**row, forecast=version,
                            pred=pred, observed=truth, abs_error=abs(pred - truth), event_errors=per))
        if sub != 'runs/core':
            continue
        core = [x for x in measurements if x['policy'] == 'all' and x['model'] == 'word']
        for label, exclude in [('full', False), ('H12_omitted_scoring_only', True)]:
            for pattern in ['burst', 'paced']:
                xx = [r for r in core if r['pattern'] == pattern and lab[r['case_id']]['provisional'] == 'deny' and (not (exclude and lab[r['case_id']]['pair_id'] == 'H12'))]
                counts = Counter((r['reason'] for r in xx))
                early = [r for r in xx if r['flag'] == '1' and r['reason'] == 'publish' and (t(r,
                        'verdict') < t(r, 'publish_attempt'))]
                checks.append(dict(test=label, pattern=pattern,
                        denied=len(xx), stops=counts['stop'], early_read=len(early), read_before_effect=sum((t(r,
                        'first_read') < t(r, 'stop_effective') for r in early)), read_before_service=sum((t(r,
                        'first_read') < t(r, 'service_start') for r in early)), early_groups=sum((len(v) >= 2 for v in groups(early,
                        'repeat', 'group').values())), all_groups=len(groups(xx, 'repeat',
                        'group'))))
    out.mkdir(exist_ok=False)
    write(out / 'queue_detail.csv', results)
    write(out / 'sensitivity.csv', checks)
    overview = []
    for keys, rr in sorted(groups(results, 'dataset', 'model', 'forecast').items()):
        overview.append(dict(dataset=keys[0], model=keys[1], forecast=keys[2],
                n=len(rr), predicted=sum((x['pred'] for x in rr)), actual=sum((x['observed'] for x in rr)),
                exact=sum((x['abs_error'] == 0 for x in rr)), mae=round(mean((x['abs_error'] for x in rr)),
                4), event_errors=sum((x['event_errors'] for x in rr))))
    write(out / 'queue.csv', overview)
if __name__ == '__main__':
    review(Path(sys.argv[1]), Path(sys.argv[2]))
