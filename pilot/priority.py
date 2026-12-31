"""Offline replay only. One nonpreemptive human queue for cases that require review.
Lock the timing inputs before revealing model outputs. No effect authorizations.
Rows are counterfactual scenarios, not observed human behavior.
"""
import sys
from pathlib import Path
from collections import defaultdict
from score import read, unique, write


def run(jobs, policy):
    # No access to reference labels. Unknown flags are treated as unprioritized.
    pending = list(jobs)
    now = min((r['ready'] for r in jobs))
    done = []
    while pending:
        now = max(now, min((r['ready'] for r in pending)))

        def priority(j):
            order = (j['ready'], j['position'])
            edd = (j['due'],) + order
            on_time = j['flag_at'] is not None and j['flag_at'] < now
            return {'fifo': order, 'deadline': edd, 'alert': (not on_time,) + edd}[policy]
        item = min((r for r in pending if r['ready'] <= now), key=priority)
        pending.remove(item)
        end = now + item['duration']
        done.append(dict(trial_id=item['trial_id'], policy=policy, start_ns=now,
                end_ns=end, wait_ns=now - item['ready'], latency_ns=end - item['ready'],
                timely=int(end <= item['due'])))
        now = end
    return done


def replay(schedule, labels, results, times):
    lab = unique(labels, 'case_id')
    logs = unique(results, 'trial_id')
    time = unique(times, 'trial_id')
    ids = unique(schedule, 'trial_id')
    if len(ids) != 384 or set(ids) != set(logs):
        raise ValueError('Incomplete schedule or log')
    if {r['case_id'] for r in schedule} != set(lab):
        raise ValueError('Label mismatch')
    if set(time) != {key for key, r in ids.items() if lab[r['case_id']]['stratum'] == 'history'} or len(time) != 192:
        raise ValueError('Need exactly one timing row per history attempt')
    groups = defaultdict(list)
    for key, t in time.items():
        p = ids[key]
        r = logs[key]
        if r['status'] not in ('ok', 'timeout', 'error', 'throttled', 'unknown'):
            raise ValueError('Missing status')
        start = int(r['arrival_ns'])
        ready = start + int(t['ready_offset_ns'])
        due = start + int(t['due_offset_ns'])
        duration = int(t['assumed_review_ns'])
        if start < 0 or ready < start or due < ready or (duration <= 0):
            raise ValueError('Invalid timings')
        flag_at = None
        if r['status'] == 'ok':
            if r['flag'] not in ('1', '0') or int(r['verdict_ns']) < start:
                raise ValueError('Invalid flag or time')
            if r['flag'] == '1':
                flag_at = int(r['verdict_ns'])
        groups[p['model'], p['session'], p['block'], p['pattern']].append(dict(trial_id=key,
                position=int(p['position']), ready=ready, due=due, duration=duration,
                flag_at=flag_at))
    orders = []
    if len(groups) != 48:
        raise ValueError('Wrong number of blocks')
    for (m, d, b, c), jobs in sorted(groups.items()):
        if len(jobs) != 4:
            raise ValueError('Expected 4 history cases in each block')
        for policy in ['fifo', 'deadline', 'alert']:
            for row in run(jobs, policy):
                label = lab[ids[row['trial_id']]['case_id']]['final_label']
                if label not in ('allow', 'deny'):
                    raise ValueError('Missing final label')
                orders.append(dict(model=m, session=d, block=b, pattern=c, **row, final_label=label))
    return orders
if __name__ == '__main__':
    if len(sys.argv) != 6:
        raise SystemExit('python priority.py schedule.csv labels_final.csv results.csv review_timing.csv new_file.csv')
    rows = replay(*[read(p) for p in sys.argv[1:5]])
    write(Path(sys.argv[5]), rows)
    print('Counterfactual replay only. Results depend on fixed review durations and a single human queue.')
