"""Rebuild summaries using local event logs. No external service."""
import argparse, math, json, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
from score import score, outcome, read, write, t
root = Path(__file__).resolve().parent
schedule = read(root / 'plan/schedule.csv')
design = {r['trial_id']: r for r in schedule}
lab = {r['case_id']: r for r in read(root / 'plan/labels_provisional.csv')}
reference = [dict(r, final_label=r['provisional']) for r in lab.values()]
preds = {(r['case_id'], r['model']): r['flag'] for r in read(root / 'predictions.csv')}


def groups(rows, *keys):
    g = defaultdict(list)
    for r in rows:
        g[tuple((r[k] for k in keys))].append(r)
    return g


def percentile(values, q):
    return sorted(values)[math.ceil(len(values) * q) - 1] if values else None


def ms(x):
    return '' if x is None else round(x / 1000000.0, 4)


def msstat(rows, start, finish, q=0.5):
    return ms(percentile([t(r, finish) - t(r, start) for r in rows if t(r,
            start) != None and t(r, finish) != None], q))


def summarize(rows):
    denied = [r for r in rows if r['bad']]
    allowed = [r for r in rows if not r['bad']]
    early = [r for r in denied if r['out'] == 'early_escape']
    opened = [r for r in allowed if r['reason'] == 'publish']
    count = lambda rr, tag: sum((r['reason'] == tag for r in rr))
    return dict(attempts=len(rows), denied=len(denied), valid=len(allowed),
            stops=count(denied, 'stop'), blocked_by_rule=count(denied, 'rule'), defer_denied=count(denied,
            'defer'), denied_read=count(denied, 'publish'), unflagged_read=sum((r['reason'] == 'publish' and r['flag'] == '0' for r in denied)),
            late_flag_read=sum((r['reason'] == 'publish' and r['flag'] == '1' and (t(r,
            'verdict') >= t(r, 'publish_attempt')) for r in denied)), early_flag_read=len(early),
            early_read_before_service=sum((t(r, 'first_read') < t(r, 'service_start') for r in early)),
            early_commit_before_service=sum((t(r, 'publish_attempt') < t(r, 'service_start') for r in early)),
            false_stops=count(allowed, 'stop') + count(allowed, 'rule'), valid_deferred=count(allowed,
            'defer'), valid_read=len(opened), p95_valid_visible_ms=msstat(opened, 'arrival',
            'visible', 0.95), p95_valid_read_ms=msstat(opened, 'arrival', 'first_read',
            0.95), p50_stage_ms=msstat(rows, 'arrival', 'staged'), p50_cutoff_ms=msstat(rows,
            'arrival', 'publish_attempt'), p50_score_ms=msstat(rows, 'slot_start', 'verdict'),
            p50_wait_score_ms=msstat(rows, 'arrival', 'slot_start'), p50_verdict_ms=msstat(rows,
            'arrival', 'verdict'), p50_wait_service_ms=msstat(rows, 'verdict', 'service_start'),
            p95_wait_service_ms=msstat(rows, 'verdict', 'service_start', 0.95), p50_service_ms=msstat(rows,
            'service_start', 'service_end'), p50_effect_ms=msstat(rows, 'arrival', 'stop_effective'),
            p95_skew_ms=msstat(rows, 'offered', 'arrival', 0.95), p95_bracket_ms=msstat(rows,
            'publish_attempt', 'visible', 0.95), p50_skew_ms=msstat(rows, 'offered', 'arrival'))


def run(src, out):
    out.mkdir(exist_ok=False)
    big = []
    explain = []
    forecast = []
    byblock = []
    diagnostic = []
    reps = []
    for kind in ('core', 'small', 'large', 'ram'):
        dest = src / kind
        cfg = json.loads((dest / 'settings.json').read_text())
        raw = read(dest / 'events.csv')
        cal = read(dest / 'calibration.csv')
        slength = {(rep, pol): st.median((t(x, 'service_end') - t(x, 'service_start') for x in data if x['service_end_ns'])) for (rep,
                pol), data in groups(cal, 'repeat', 'policy').items()}
        assert len(raw) == cfg['repeats'] * sum((192 if x in ['gate', 'plain'] else 384 for x in cfg['policies']))
        for r in raw:
            r['kind'] = kind
            p = design[r['trial_id']]
            for k in ['session', 'block', 'pattern', 'position', 'case_id']:
                assert p[k] == r[k]
            r['bad'] = lab[r['case_id']]['provisional'] == 'deny'
            r['stratum'] = lab[r['case_id']]['stratum']
            r['out'] = r['reason']
            assert (r['reason'] == 'publish') == (r['visible_ns'] != '') == (r['first_read_ns'] != '')
            assert t(r, 'offered') <= t(r, 'arrival') <= t(r, 'stage_start') <= t(r,
                    'staged') <= t(r, 'publish_attempt') <= t(r, 'observed_until')
            if r['visible_ns']:
                assert t(r, 'publish_attempt') <= t(r, 'visible') <= t(r,
                        'first_read') <= t(r, 'observed_until')
            if r['model'] != 'none':
                assert r['flag'] == preds[r['case_id'], r['model']]
                r['out'] = outcome(r, r['bad'])
                assert r['out'] != 'unknown'
                if r['reason'] == 'stop':
                    assert t(r, 'stop_effective') < t(r, 'publish_attempt')
                if r['policy'] == 'hold':
                    assert int(r['flag']) == int(r['reason'] == 'stop')
            if r['policy'] == 'plain':
                assert r['reason'] == 'publish'
            if r['policy'] == 'gate':
                assert r['reason'] == ('defer' if r['stratum'] == 'history' else 'rule' if r['bad'] else 'publish')
        for (rep, pol), rs in groups(raw, 'repeat', 'policy').items():
            if pol in ('plain', 'gate'):
                assert len(set((r['trial_id'] for r in rs))) == len(rs) == 192
                continue
            blocks, ds = score(schedule, reference, rs)
            for d in ds:
                d['model'] = {'H': 'word', 'S': 'char'}[d['model']]
                byblock.append(dict(kind=kind, repeat=rep, policy=pol, **d))
        for (rep, grp), rr in groups(raw, 'repeat', 'group').items():
            assert len(rr) == 8
            first = rr[0]
            assert [int(x['position']) for x in rr] == list(range(1, 9))
            pol = first['policy']
            if pol in ('plain', 'gate', 'hold'):
                continue
            s0 = slength[rep, pol]
            future = 0
            true = 0
            guess = 0
            last = 0
            for r in sorted((x for x in rr if x['enqueue_ns']), key=lambda x: t(x, 'enqueue')):
                assert last <= t(r, 'service_start')
                last = t(r, 'service_end')
                future = max(t(r, 'enqueue'), future) + s0
                guess += int(r['bad'] and r['flag'] == '1' and (future < t(r, 'publish_attempt')))
                true += int(r['bad'] and r['reason'] == 'stop')
            v = dict(kind=kind, repeat=rep, group=grp, policy=pol,
                    model=first['model'], session=first['session'], block=first['block'],
                    pattern=first['pattern'], median_cal_ms=ms(s0))
            forecast.append(dict(**v, pred=guess, observed=true, abs_error=abs(true - guess),
                    match=int(true == guess)))
            for r in rr:
                if r['out'] == 'early_escape':
                    explain.append(dict(**v, trial_id=r['trial_id'],
                            case_id=r['case_id'], stratum=r['stratum'], **{k + '_ms': ms(t(r,
                            k) - t(r, 'arrival')) for k in ('slot_start', 'verdict', 'service_start',
                            'publish_attempt', 'visible', 'first_read', 'stop_effective')}))
        big += raw
    for fname, keys in [('summary', ('kind', 'policy', 'model', 'pattern')),
            ('by_type', ('kind', 'policy', 'model', 'pattern', 'stratum')), ('by_repeat',
            ('kind', 'policy', 'model', 'pattern', 'repeat')), ('by_session', ('kind',
            'policy', 'model', 'pattern', 'repeat', 'session')), ('by_order', ('kind',
            'policy', 'model', 'pattern', 'dispatch_first'))]:
        rows = [dict(**dict(zip(keys, k)), **summarize(g)) for k, g in sorted(groups(big, *keys).items())]
        write(out / (fname + '.csv'), rows)
    for r in big:
        if r['model'] != 'none':
            assert int(r['reason'] == 'publish' and r['bad']) == int(r['out'] in ['early_escape',
                    'other_escape'])
    for key, g in sorted(groups(byblock, 'kind', 'policy', 'model', 'block').items()):
        diagnostic.append(dict(zip(('kind', 'policy', 'model', 'block',
                'mean_pp', 'session1_pp', 'session2_pp', 'negative_sessions', 'total_sessions'),
                [*key, *[round(st.mean((r[n] for r in g)) * 100, 3) for n in ('mean_delta',
                'session1', 'session2')], sum((x[t] < 0 for t in ('session1', 'session2') for x in g)),
                len(g) * 2])))
    write(out / 'pairs.csv', byblock)
    write(out / 'blocks.csv', diagnostic)
    write(out / 'forecast.csv', forecast)
    if explain:
        write(out / 'early_reads.csv', explain)
    fr = []
    for k, g in sorted(groups(forecast, 'kind', 'policy', 'model', 'pattern').items()):
        fr.append(dict(zip(('kind', 'policy', 'model', 'pattern', 'n_groups',
                'exact', 'predicted', 'prevented', 'MAE'), [*k, len(g), sum((x['match'] for x in g)),
                sum((x['pred'] for x in g)), sum((x['observed'] for x in g)), round(st.mean((x['abs_error'] for x in g)),
                4)])))
    write(out / 'baseline.csv', fr)
    tag = ['kind', 'policy', 'model', 'pattern', 'denied', 'stops', 'denied_read',
            'unflagged_read', 'late_flag_read', 'early_flag_read', 'false_stops', 'valid_read',
            'p95_valid_visible_ms']
    print('Tests:', len(big), 'visible:', sum((bool(r['visible_ns']) for r in big)),
            'missing:', sum((r['out'] == 'unknown' for r in big)))
    print(*tag)
    for r in read(out / 'summary.csv'):
        print(*[r[k] for k in tag])
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('runs', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    run(a.runs, a.output)
