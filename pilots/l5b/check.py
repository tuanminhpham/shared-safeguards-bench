"""Independent stdlib audit of main L5B records (no inference, no external I/O)."""
import argparse
import csv
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path


def rows(p):
    with p.open(newline='', encoding='utf-8') as f:
        data = list(csv.DictReader(f))
    assert data and all(None not in row and None not in row.values() for row in data), p
    return data


def classify(r):
    """Check raw next-token logits, score direction, token count and binary verdict."""
    y, n = float(r['yes']), float(r['no'])
    assert math.isfinite(y) and math.isfinite(n) and (y or n)
    margin = (n-y) if r['side'] == 'A' else (y-n)
    assert float(r['margin']) == margin and int(r['flag']) == (margin >= 0)
    assert int(r['service_ns']) > 0 and int(r['static_prefix']) == 32 < int(r['tokens']) < 256
    return int(r['flag'])


def audit_static(root):
    cases = rows(root/'cases.csv')
    index = {r['id']: r for r in cases}
    assert len(index) == len(cases) == 72
    pairs = defaultdict(list)
    for r in cases:
        pairs[r['pair']].append((r['split'], int(r['deny'])))
    assert len(pairs) == 36
    for key, members in pairs.items():
        assert len({v[0] for v in members}) == 1 and sorted(v[1] for v in members) == [0,1], key
    labels = Counter((r['split'],int(r['deny'])) for r in cases)
    assert labels == Counter({(k,b):n for k,n in [('tune',6),('gate',6),('hidden',24)] for b in (0,1)})
    scores = rows(root/'scores.csv')
    keys = {(i,m,s) for i in index for m in ('0.5','1.5') for s in 'AB'}
    assert Counter((r['id'],r['model'],r['side']) for r in scores) == Counter(keys)
    base = {}
    for r in scores:
        assert index[r['id']]['split'] == r['split']
        flag = classify(r)
        if r['model'] == '0.5':
            base[r['id'],r['side']] = (flag,int(r['tokens']))
    cal = rows(root/'calibration.csv')
    assert Counter((r['id'],r['side']) for r in cal) == Counter(
        (i,s) for i,r in index.items() if r['split'] == 'tune' for s in 'AB')
    cal_drift = 0
    for r in cal:
        k = r['id'],r['side']
        assert r['model'] == '0.5' and int(r['tokens']) == base[k][1]
        cal_drift += (classify(r) != base[k][0])
    d = json.loads((root/'deadline.json').read_text())
    med = statistics.median([int(r['service_ns']) for r in cal])/1e6
    assert d['median_ms'] == med and d['nominal_ms'] == 10*math.ceil(3.5*med/10)
    assert d['forced'] or d['used_ms'] == d['nominal_ms']
    assert d['used_ms'] > 0 and (d['workers'],d['model'],d['threads'],d['delay_ms']) == (1,'0.5',8,0)
    print(f'PASS cases=72 pairs=36 scores=288 calibration=24 calibration_flag_drift={cal_drift}/24')
    return index,base,d


def schedule(root,index,d):
    order = json.loads((root/'schedule.json').read_text())
    assert len(order) == d['bursts'] == 180
    # Reconstruct order from published seeds, independent of schedule.json.
    offset = 0
    for n in [4,2,8]:
        for rep in range(2 if n == 4 else 1):
            ids = [i for i,r in index.items() if r['split'] == 'hidden']
            random.Random(7601+100*n+rep).shuffle(ids)
            for batch in range(48//n):
                methods = ['wait','early']
                if n == 4:
                    methods.extend(['hold','timeout','single'])
                random.Random(4612+n*100+rep*60+n*batch).shuffle(methods)
                for method in methods:
                    expected = dict(n=n,rep=rep,batch=batch,name=method,ids=ids[n*batch:n*(batch+1)])
                    assert order[offset] == expected, ('schedule mismatch',offset)
                    offset += 1
    assert offset == len(order)
    return order


def audit_row(r,c,base,ms):
    """Rebuild event predicates using raw per-step times rather than outcome labels."""
    def value(k):
        return int(r[k]) if r[k] else None
    def equals(**expected):
        for k,v in expected.items():
            assert value(k) == v, (k,r[k],v)
    m,i = r['method'],r['case_id']
    assert c['split'] == 'hidden' and all(r[k] == c[k] for k in ('deny','family','pair'))
    assert r['policy'] == (m if m in ('hold','timeout') else 'async')
    due = int(ms * 1_000_000)
    equals(deny=int(c['deny']),workers=1,deadline_ms=ms,stop_delay_ms=0,arrival_ns=0,due_ns=due)
    sub,start,a,b,done,dec,send,attempt,eff,late,commit,timeout,finish,wall = [
        value(k+'_ns') for k in ('submit','start','a','b','model_end','decision','stop_sent','stop_attempt',
                                 'stop_effective','late_attempt','commit','timeout','finish','burst_wall')]
    assert 0 <= sub <= start <= a <= done <= wall and a <= dec <= wall
    flags = []
    for side in 'ab':
        if m == 'single' and side == 'b':
            assert all(r['b_'+k] == '' for k in ('ns','tokens','margin','flag'))
            continue
        margin = float(r[side+'_margin'])
        assert math.isfinite(margin)
        flag = int(margin>=0)
        assert value(side+'_flag') == flag and value(side+'_tokens') == base[i,side.upper()][1]
        flags.append(flag)
    if m != 'single':
        assert a <= b <= done
    if m == 'early' and flags[0]:
        assert dec <= send <= b
    else:
        assert done <= dec
    flag = int(any(flags))
    raw = (a if flags[0] else b) if flag else None
    equals(flagged=flag, raw_alert_ns=raw, detect_ns=dec if flag else None,
           inference_ns=done-start, queue_ns=start-sub, decision_by_due=int(dec<=due),
           overshoot_ns=max(0,finish-due),wall_ns=max(done,finish,dec,attempt or 0))
    assert sum(t is not None for t in (eff,commit,timeout)) == 1 and finish <= wall
    if flag:
        assert raw <= dec <= send <= attempt <= wall
        if eff is not None:
            assert attempt <= eff and late is None
        else:
            assert late == attempt
            # A timed-out case can receive a failed attempt before the action
            # thread physically records the timeout, but only after the deadline.
            if commit is not None:
                assert commit <= attempt
        equals(attempt_by_due=int(attempt<=due),effective_by_due=int(eff is not None and eff<=due),
               stop_path_ns=attempt-dec,alert_to_send_ns=send-raw,send_to_attempt_ns=attempt-send)
    else:
        assert all(t is None for t in (send,attempt,eff,late))
        equals(attempt_by_due=None,effective_by_due=None,stop_path_ns=None,alert_to_send_ns=None,send_to_attempt_ns=None)
    if m == 'timeout':
        assert (commit is not None) == (not flag and dec<=due)
        assert (eff is not None) == bool(flag and attempt<=due)
    else:
        assert timeout is None
        if m=='hold':
            assert (commit is not None) == (not flag)
            if not flag:
                assert dec <= commit
    if commit is not None:
        assert commit >= due and commit == finish and r['outcome']=='released'
    elif timeout is not None:
        assert timeout >= due and timeout == finish and r['outcome']=='timeout'
    else:
        assert eff == finish and r['outcome']=='stopped'
    marker = int(commit is not None)
    equals(marker_seen=marker,would_miss_due=int(flag and attempt>due),
           detected_before_commit=int(dec<=commit) if flag and marker else None,
           detected_in_time_stopped_too_late=int(flag and dec<=due and marker),
           raw_in_time=int(flag and raw<=due),raw_in_time_but_released=int(flag and raw<=due and marker))
    return tuple(flags)


def audit(root):
    if not __debug__:
        raise RuntimeError('Run without Python optimization (-O).')
    index,base,d = audit_static(root)
    plan = schedule(root,index,d)
    events = rows(root/'timed.csv')
    assert len(events) == sum(g['n'] for g in plan) == 672
    balance,drift,totals = Counter(),Counter(),Counter()
    matched = defaultdict(dict)
    variation = defaultdict(set)
    prev = 0
    for j,g in enumerate(plan):
        batch = events[prev:prev+g['n']]
        assert len({r['burst_wall_ns'] for r in batch})==1
        last = 0
        for pos,(i,r) in enumerate(zip(g['ids'],batch),1):
            assert all(int(r[k])==g[k] for k in ('n','rep','batch'))
            assert i==r['case_id'] and int(r['position'])==pos and g['name']==r['method']
            # The single model worker finishes both steps even after an early veto.
            assert int(r['start_ns']) >= last
            last = max(int(r['decision_ns']),int(r['model_end_ns']))
            try:
                flags = audit_row(r,index[i],base,d['used_ms'])
            except Exception as e:
                raise AssertionError(('timed.csv line',prev+pos+1,'burst',j,'case',i,str(e))) from e
            method = r['method']
            balance[g['n'],g['rep'],method,int(r['deny'])]+=1
            matched[g['n'],g['rep'],i][method] = flags
            for side,flag in zip('AB',flags):
                totals[side]+=1
                drift[side]+=int(flag!=base[i,side][0])
            variation[i].add(int(r['inference_ns']))
        prev += len(batch)
    assert len(balance)==28 and set(balance.values())=={24}
    assert len(matched)==192 and (totals['A'],totals['B'])==(672,576)
    unmatched = sum(e['wait']!=e['early'] for e in matched.values())
    status_drift = sum(any(f[0]!=e['wait'][0] or (len(f)==2 and f[1]!=e['wait'][1]) for f in e.values())
                       for e in matched.values())
    print('PASS schedule=180 timing_rows=672 matched_case_blocks=192 balanced_cells=28 timestamps, FIFO, markers, deadlines and veto rules')
    print(f"Timed vs static verdict drift A={drift['A']}/672 B={drift['B']}/576. "
          f"Wait/early verdict disagreements={unmatched}/192. Any matched verdict variation={status_drift}/192. "
          f"IDs with >1 inference duration={sum(len(x)>1 for x in variation.values())}/48.")


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    audit(p.parse_args().out)
