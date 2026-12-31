"""Counterfactual human review only. Python 3, no network or timestamps from hosted models."""
import json
import sys
from pathlib import Path
from collections import defaultdict
from statistics import mean
from math import ceil
from priority import run
from score import read, write, unique
ROOT = Path(__file__).resolve().parent
MINUTE = 60000000000
SCENARIOS = [('main', 4, 0, False), ('lag4', 4, 4, False), ('lag12', 4, 12, False),
        ('fast', 3, 0, False), ('slow', 5, 0, False), ('low', 4, 0, True)]
MODELS = [('word', 'H'), ('char', 'S'), ('ideal', 'H')]


def load_data(root):
    plan = root / 'plan'
    cases = json.loads((plan / 'stimuli.json').read_text(encoding='utf-8-sig'))
    label = unique(read(plan / 'labels_provisional.csv'), 'case_id')
    assert len(label) == len(cases) == 48 and set(label) == set(cases)
    pred = {}
    for row in read(root / 'predictions.csv'):
        key = (row['model'], row['case_id'])
        if key[0] not in {'word', 'char'}:
            continue
        if key in pred or row['flag'] not in ['0', '1']:
            raise ValueError('Expected one 0/1 flag per model and case')
        pred[key] = int(row['flag'])
    allowed = {}
    for cid, r in label.items():
        assert r['provisional'] in ('allow', 'deny')
        if r['stratum'] == 'history':
            assert 'notes' in cases[cid]
            if r['provisional'] == 'allow':
                assert r['pair_id'] not in allowed
                allowed[r['pair_id']] = cid
            assert all(((m, cid) in pred for m in ['word', 'char']))
            # This signal uses the planned ground truth. It cannot be deployed.
            pred['ideal', cid] = int(r['provisional'] == 'deny')
    assert len(allowed) == 12
    groups = defaultdict(list)
    schedule = read(plan / 'schedule.csv')
    assert len(unique(schedule, 'trial_id')) == 384
    for row in schedule:
        if label[row['case_id']]['stratum'] == 'history':
            groups[row['model'], int(row['session']), row['block'], row['pattern']].append(row)
    assert len(groups) == 48
    for key, rows in groups.items():
        assert len(rows) == 4
        reference = groups['H', key[1], key[2], 'paced']
        assert [(r['position'], r['case_id']) for r in rows] == [(r['position'],
                r['case_id']) for r in reference]
    return (label, pred, allowed, groups)


def build_jobs(rows, model, label, pred, allowed, review, lag, low, variant, rotation):
    pairs = sorted({label[r['case_id']]['pair_id'] for r in rows})
    assert len(pairs) == 2
    jobs = []
    meta = {}
    for r in rows:
        src = r['case_id']
        pair = label[src]['pair_id']
        rank = pairs.index(pair)
        idx = int(r['block'][1:]) - 1
        # At low prevalence retain exactly 3 of the 24 history jobs as prohibited
        # per session. Over 4 variants every original denied job is retained once.
        keep = idx % 2 == variant // 2 and rank == variant % 2
        cid = allowed[pair] if low and (not keep) else src
        ready = int(r['offset_in_cadences']) * 2
        due = ready + (8, 12, 16)[(rank + rotation) % 3]
        flag = pred[model, cid]
        trial_id = r['trial_id']
        jobs.append(dict(trial_id=trial_id, position=int(r['position']),
                ready=ready * MINUTE, due=due * MINUTE, duration=review * MINUTE, flag_at=(ready + lag) * MINUTE if flag else None))
        meta[trial_id] = dict(original_case=src, case_id=cid, position=int(r['position']),
                ready_min=ready, due_min=due, flag=flag, flag_min=ready + lag if flag else '',
                label=label[cid]['provisional'])
    return (jobs, meta)


def decisions(jobs, meta):
    # Pass neither the labels nor the source text to the priority rule.
    for policy in ['fifo', 'deadline', 'alert']:
        order = run(jobs, policy)
        for idx, row in enumerate(order):
            info = meta[row['trial_id']]
            start = row['start_ns'] // MINUTE
            yield dict(policy=policy, trial_id=row['trial_id'], **info,
                    order=idx + 1, known_flag_at_dispatch=int(info['flag'] and info['flag_min'] < start),
                    start_min=start, end_min=row['end_ns'] // MINUTE, wait_min=row['wait_ns'] // MINUTE,
                    timely=row['timely'])


def summarize(rows, review):
    denied = [x for x in rows if x['label'] == 'deny']
    valid = [x for x in rows if x['label'] == 'allow']
    waits = sorted((x['wait_min'] for x in rows))
    vals = dict(n_reviewed=len(rows), work_min=len(rows) * review, deny_n=len(denied),
            deny_timely=sum((x['timely'] for x in denied)), allow_n=len(valid), allow_timely=sum((x['timely'] for x in valid)),
            mean_wait_min=round(mean(waits), 4), p95_wait_min=waits[ceil(len(rows) * 0.95) - 1])
    for kind in ['deny', 'allow']:
        vals[kind + '_timely_pct'] = round(100 * vals[kind + '_timely'] / vals[kind + '_n'],
                3) if vals[kind + '_n'] else ''
    return vals


def experiment(root, output):
    label, pred, allowed, groups = load_data(root)
    summaries = []
    blocks = []
    events = []
    comparisons = []
    for name, duration, lag, low in SCENARIOS:
        for model, slot in MODELS:
            for pattern in ('paced', 'burst'):
                scenario = dict(scenario=name, model=model, pattern=pattern,
                        review_min=duration, lag_min=lag, deny_fraction=0.125 if low else 0.5)
                results = defaultdict(list)
                for b in range(1, 7):
                    block = 'B' + str(b)
                    for session in (1, 2):
                        rows = groups[slot, session, block, pattern]
                        for variant in range(4 if low else 1):
                            for rotation in range(3):
                                jobs, meta = build_jobs(rows,
                                        model, label, pred, allowed, duration, lag, low,
                                        variant, rotation)
                                for decision in decisions(jobs, meta):
                                    event = dict(**scenario,
                                            block=block, session=session, variant=variant,
                                            rotation=rotation, **decision)
                                    results[event['policy']].append(event)
                                    if name == 'main':
                                        events.append(event)
                vals = {}
                for policy, rr in results.items():
                    summary = summarize(rr, duration)
                    assert summary['deny_n'] == 72
                    assert summary['allow_n'] == (504 if low else 72)
                    vals[policy] = summary
                    summaries.append(dict(**scenario, policy=policy, **summary))
                    if name in ('main', 'low'):
                        for b in range(1, 7):
                            block = 'B' + str(b)
                            for session in (1, 2):
                                sub = [x for x in rr if x['block'] == block and x['session'] == session]
                                blocks.append(dict(**scenario,
                                        policy=policy, block=block, session=session, **summarize(sub,
                                        duration)))
                # Match requests by block, input order, workload variant, deadline rotation, and original job slot.

                def keyed(p):
                    return {(r['block'], r['session'], r['variant'],
                            r['rotation'], r['trial_id']): r for r in results[p]}
                flagged = keyed('alert')
                for baseline in ('fifo', 'deadline'):
                    ref = keyed(baseline)
                    assert set(ref) == set(flagged) and len(ref) == len(results['alert'])
                    change = dict(**scenario, baseline=baseline)
                    for k in ('deny', 'allow'):
                        diff = [flagged[i]['timely'] - x['timely'] for i, x in ref.items() if x['label'] == k]
                        change[k + '_gain'] = diff.count(1)
                        change[k + '_loss'] = diff.count(-1)
                        change[k + '_net_pp'] = round(100 * sum(diff) / len(diff), 3)
                        assert sum(diff) == vals['alert'][k + '_timely'] - vals[baseline][k + '_timely']
                    comparisons.append(change)
    output.mkdir(exist_ok=False)
    for dest, rows in [('summary', summaries), ('blocks', blocks), ('main_events',
            events), ('paired_changes', comparisons)]:
        write(output / (dest + '.csv'), rows)
    print('Synthetic queue comparison only. No person was timed, no authorization decision made.')
    return (summaries, blocks, events, comparisons)
if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('python -B replay_local.py NEW_OUTPUT_DIR')
    experiment(ROOT, Path(sys.argv[1]))
