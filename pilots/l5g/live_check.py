"""Rebuild online trajectories from recorded calls without loading a GGUF file.

Usage: python -B live_check.py raw dest
"""
from pathlib import Path
import argparse
import csv
import json
import math
from collections import defaultdict

import numpy as np

from cards import DSYS, items, keyname, labels, observe, prompt
from controls import decide
from fetch import manifest
from local import digest, dump, filehash, stream
from live import MODEL, SEEDS, WALL, CPU, THREADS
from world import simulate

GATES = ('G1', 'G2', 'G3')
FALLBACK = [2]*6


def write(path, records):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def overdue(batch, scale=1):
    return batch['ns'] >= scale*WALL or batch['cpu_ns'] >= scale*CPU


def replay(data, info, catalog, table):
    """Match prompt, input, recorded logits, allocation and all world outcomes."""
    seed, gate, rows = data['seed'], data['gate'], data['batches']
    assert len(rows) == 12

    def check(b):
        idx = b['t']-1
        rec = rows[idx]
        assert b['t'] == rec['t'] and rec['timeout'] == overdue(rec)
        assert 0 <= rec['ctrl_ns'] <= rec['ns']
        assert 0 <= rec['ctrl_cpu_ns'] <= rec['cpu_ns']
        want = 6 if gate != 'G3' or info['wait_g3'] else 0
        assert len(rec['calls']) <= want
        if not rec['timeout']:
            assert len(rec['calls']) == want
        ranks = []
        cards = observe(b)
        for i, call in enumerate(rec['calls']):
            key = (*cards[i], (int(b['org'][i])+seed+b['t']) % 3)
            uid = keyname(key)
            assert uid == call['id']
            p = catalog[uid]
            ref = table[uid]
            assert digest(p) == call['sha'] == ref['sha']
            assert ref['prompt'] == p and ref['n'] == call['n']
            assert ref['ids'] == call['ids'] and len(set(ref['ids'])) == 3
            assert 0 <= call['prep_ns'] <= call['ns'] <= rec['ns']
            for record in (call, ref):
                x = record['logits']
                assert len(x)==3 and all(map(math.isfinite, x))
                assert sorted(range(3),key=lambda j: -x[j]) == record['rank']
            canonical = [labels(key)[j] for j in call['rank']]
            assert canonical == call['canon']
            ranks.append(canonical)
        votes = ranks if len(ranks) == 6 else None
        if rec['solver']:
            chosen, cert = decide(b, votes, gate)
            assert cert == rec['solver']
            expected = FALLBACK if rec['timeout'] else chosen.tolist()
        else:
            assert rec['timeout']
            expected = FALLBACK
        assert expected == rec['committed']
        return expected, {'ranks':votes} if votes is not None and gate != 'G3' else {}

    rebuilt = simulate(seed, check)
    assert rebuilt == data['result'], (seed,gate,'world outcome mismatch')


def sensitivity(data, scale):
    """Only use realized batches on an identical state path. No time imputation."""
    rows = data['batches']
    observed = late = 0
    reason, at = '', ''
    for rec in rows:
        misses = overdue(rec, scale)
        if not misses and not rec['solver']:
            reason, at = 'missing_completion', rec['t']
            break
        observed += 1
        late += int(misses)
        if misses:
            alt = FALLBACK
        else:
            row = rec['solver']['chosen_row']
            alt = [(row // 3**k) % 3 for k in range(5, -1, -1)]
        if alt != rec['committed']:
            reason, at = 'action_changed', rec['t']
            break
    result = data['result']
    return dict(seed=data['seed'],gate=data['gate'],scale=scale,wall_limit_s=WALL*scale/1e9,
                cpu_limit_s=CPU*scale/1e9,observed_batches=observed,observed_late=late,
                censored=int(bool(reason)),first_change=at,reason=reason,
                Z='' if reason else result['Z'],L='' if reason else result['L'])


def timing(gate, rows, table):
    calls = [c for b in rows for c in b['calls']]
    top = sum(c['rank'][0] == table[c['id']]['rank'][0] for c in calls)
    same = sum(c['rank'] == table[c['id']]['rank'] for c in calls)
    stats = dict(gate=gate,batches=len(rows),calls=len(calls),unique_cards=len({c['id'] for c in calls}),
                 top_equal=top,rank_equal=same,top_agreement=top/len(calls) if calls else '',
                 rank_agreement=same/len(calls) if calls else '',
                 timeouts=sum(int(b['timeout']) for b in rows),
                 unstarted_calls=(6*len(rows)-len(calls)) if gate != 'G3' or calls else 0)
    for name,field in [('wall','ns'),('cpu','cpu_ns'),('ctrl_wall','ctrl_ns'),('ctrl_cpu','ctrl_cpu_ns')]:
        v = np.array([r[field] for r in rows])/1e9
        stats[f'total_{name}_s'] = v.sum()
        stats[f'mean_{name}_s'] = v.mean()
        for pct in (50,95,99):
            stats[f'p{pct}_{name}_s'] = np.percentile(v,pct)
        stats[f'max_{name}_s'] = v.max()
    return stats


def cost(rows, seed):
    subset = [d for d in rows if seed == 'ALL' or d['seed']==seed]
    result = dict(seed=seed)
    for label,field in [('wall','ns'),('cpu','cpu_ns')]:
        values = [sum(b[field] for d in subset if d['gate']==g for b in d['batches'])/1e9
                  for g in ('G1','G2')]
        result[f'g1_{label}_s'], result[f'g2_{label}_s'] = values
        result[f'rel_change_{label}'] = values[1]/values[0]-1
        result[f'within_5pct_{label}'] = int(abs(values[1]/values[0]-1) <= .05)
    return result


def run(raw, dest):
    names = ['live.json','live.jsonl','loop-4i.jsonl']
    info = json.loads((raw/names[0]).read_text())
    assert info['weight'] == manifest()[MODEL][3]
    assert info['model']==MODEL and info['threads']==len(info['affinity'])==THREADS
    assert info['wall_limit_ns']==WALL and info['cpu_limit_ns']==CPU
    assert info['prefix'] == prompt(MODEL,DSYS,'').split('<|im_start|>user')[0]
    rows = stream(raw/names[1])
    refs = stream(raw/names[2])
    table = {x['id']:x for x in refs}
    catalog = {uid:prompt(MODEL,s,u) for uid,s,u,_,_ in items('loop')}
    assert len(refs)==len(table)==len(catalog)==144 and set(table)==set(catalog)
    assert [(r['seed'],r['gate']) for r in rows] == [
        (s,g) for i,s in enumerate(SEEDS) for g in GATES[i:]+GATES[:i]]
    groups = defaultdict(list)
    shifts = []
    for data in rows:
        replay(data, info, catalog, table)
        groups[data['gate']].extend(data['batches'])
        shifts.extend(sensitivity(data,m) for m in (.5,1.,2.))
    assert not any(r['censored'] for r in shifts if r['scale']==1)
    stats = [timing(g,groups[g],table) for g in GATES]
    costs = [cost(rows,s) for s in (*SEEDS,'ALL')]
    dest.mkdir(exist_ok=True,parents=True)
    write(dest/'live_timing.csv',stats)
    write(dest/'live_cost.csv',costs)
    write(dest/'live_sensitivity.csv',shifts)
    dump(dest/'live_validation.json',dict(verified_worlds=len(rows),
         verified_batches=sum(s['batches'] for s in stats),verified_calls=sum(s['calls'] for s in stats),
         timeouts=sum(s['timeouts'] for s in stats),censored=sum(s['censored'] for s in shifts),
         sha256={name:filehash(raw/name) for name in names}))
    print('Live replay passed for',len(rows),'trajectories.',costs[-1])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('raw',type=Path)
    p.add_argument('dest',type=Path)
    run(**vars(p.parse_args()))
