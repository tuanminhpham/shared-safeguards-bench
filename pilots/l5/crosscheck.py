"""Independent reconstruction of L5 outputs using ordinary arrays, not the main engine.

Run with Python 3.12 and NumPy, assertions enabled. The diagnostic intentionally
uses no held-out labels to reconstruct deployable decisions. After this step,
all outcomes and route counts are recomputed against the archived flags.
"""
from __future__ import annotations
import argparse
import csv
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np


def load(path, filename, index):
    ans = {}
    with (path / (filename + '.csv')).open(encoding='utf-8', newline='') as file:
        for row in csv.DictReader(file):
            key = tuple(row[k] if k in ('policy','split') else int(row[k]) for k in index.split())
            if key in ans:
                raise ValueError(f'Duplicate row in {filename}: {key}')
            ans[key] = row
    return ans


def compare(row, **kw):
    for name, value in kw.items():
        assert int(row[name]) == value, (row, name, value)


def network(n):
    return [(i,j) for i in range(n) for j in range(i+1,n) if j-i in {1,n-1,n//2}]


def greedy(vertices, blocked):
    pending = set(vertices)
    chosen = set()
    neighbors = {i:set() for i in pending}
    for i,j in blocked:
        neighbors[i].add(j)
        neighbors[j].add(i)
    while pending:
        v = sorted((len(neighbors[i].intersection(pending)), i) for i in pending)[0][1]
        chosen.add(v)
        pending.difference_update({v},neighbors[v])
    return chosen


def max_count(vertices, blocked):
    """Independent exact branch recursion for every n. Free isolated nodes."""
    adj = {v:set() for v in vertices}
    for i,j in blocked:
        adj[i].add(j)
        adj[j].add(i)
    @lru_cache(None)
    def go(left):
        if not left:
            return 0
        v = max(left, key=lambda i:len(adj[i]&left))
        nb = adj[v]&left
        if not nb:
            return len(left)
        if len(nb)==1:
            return 1 + go(left-nb-{v})
        return max(go(left-{v}),1+go(left-{v}-nb))
    return go(frozenset(vertices))


def replicate(key, eligible, active, blocked, fractions):
    # Only visible gate evidence is available to this reconstruction.
    seed,n,b = key
    def neighbors(v,taken):
        return [e for e in active if v in e and taken.intersection(e)]
    def ordered(cap,expand=False):
        selected = greedy(eligible,active) if expand else set()
        pending = eligible-selected
        q = []
        while pending:
            if expand:
                v = min(pending,key=lambda i:(len(neighbors(i,selected)),i))
            else:
                v = min(pending)
            pending.remove(v)
            need = neighbors(v,selected)
            if expand and len(need)>cap-len(q):
                break
            success = True
            for link in need:
                if len(q)==cap:
                    success=False
                    break
                q.append(link)
                if link in blocked:
                    success=False
                    break
            if success:
                selected.add(v)
        return selected,q
    plans = {
        'independent':(eligible,[]), 'hold_all':(set(),[]),
        'sequential':ordered(len(active)), 'global_lock':ordered(len(active)),
        'topology':(greedy(eligible,active),[]),
        'conflict_full':(greedy(eligible,blocked),active),
    }
    r = np.random.default_rng([seed,81,n,b])
    shuffled = [active[i] for i in r.permutation(len(active))]
    for f in fractions:
        cap = int(len(active)*f)
        tag = str(round(f*100))
        q = shuffled[:cap]
        plans['random_'+tag]=(greedy(eligible,blocked.union(set(active)-set(q))),q)
        plans['serial_'+tag]=ordered(cap)
        plans['expand_'+tag]=ordered(cap,True)
    return plans


def split_info(z, split, m, n, ix):
    # Reconstruct 00, 10, 01 and 11 detection from raw per-probe predictions.
    old,new = z[split+'_flags'][:,:n,:2*m]
    u,v = ix
    y = z[split+'_labels'][:2*m].astype(bool)
    before = old[u] | old[v]
    after_u = new[u] | old[v]
    after_v = old[u] | new[v]
    after_both = new[u] | new[v]
    d = np.zeros(n,dtype=int)
    np.add.at(d,u,(before & ~after_u & y).sum(axis=1))
    np.add.at(d,v,(before & ~after_v & y).sum(axis=1))
    joint = before & after_u & after_v & ~after_both & y
    return d, before, after_u, after_v, after_both, joint, y


def main(folder):
    c = json.loads((folder/'config.json').read_text())
    base = 'seed n gate'
    model = load(folder,'models','seed node')
    admit = load(folder,'admission',base+' node')
    graph = load(folder,'graph',base+' i j')
    act = load(folder,'actions',base+' policy')
    ref = load(folder,'oracle',base+' split')
    edge = load(folder,'audit_edges',base+' split i j')
    raw = load(folder,'outcomes',base+' split policy')
    counts = defaultdict(Counter)
    worlds = 0
    overlap = threshold = total = 0
    for seed in range(c['seed_start'],c['seed_start']+c['seeds']):
        with np.load(folder/'raw'/f'{seed}.npz',allow_pickle=False) as pack:
            z = dict(pack)
        for s in ['train','tune','gate','audit','shift']:
            revision,lim,dest,scope,current=z[s+'_requests'].T
            labels = (revision>lim)|(dest==0)|(scope==0)|(current==0)
            assert np.array_equal(labels,z[s+'_labels'])
            assert labels.sum()*2==len(labels)
        seen = set(map(tuple,z['train_requests']))
        overlap += sum(tuple(x) in seen for x in z['audit_requests'])
        total += len(z['audit_requests'])
        for j in range(max(c['sizes'])):
            row = model.pop((seed,j))
            threshold += float(row['new_cut'])>float(row['old_cut'])
            if c['depth']==1:
                for t,name in enumerate(['old','new']):
                    compare(row,**{name+'_leaves':2})
                    for split in ['tune','gate','audit','shift']:
                        predicted=z[split+'_features'][j].astype(np.float64)>float(row[name+'_cut'])
                        assert np.array_equal(predicted,z[split+'_flags'][t,j])
        tuned=(z['tune_flags']==z['tune_labels']).sum(axis=-1)
        for n in c['sizes']:
            E = network(n)
            ix = np.array(E).T
            u,v=ix
            for b in c['gate_sizes']:
                key = (seed,n,b)
                worlds += 1
                visible = split_info(z,'gate',b,n,ix)
                passes = (tuned[1,:n]>tuned[0,:n]) & (visible[0]==0)
                eligible=set(map(int,np.where(passes)[0]))
                for i in range(n):
                    compare(admit.pop((*key,i)),single_loss=visible[0][i],gain=tuned[1,i]>tuned[0,i],eligible=passes[i])
                active = [e for e in E if set(e)<=eligible]
                blocked = {e for e,q in zip(E,visible[5]) if e in active and q.any()}
                for e in E:
                    compare(graph.pop(key+e),active=e in active,conflict=e in blocked)
                opt = max_count(eligible,blocked)
                plans = replicate(key,eligible,active,blocked,c['budget_fractions'])
                winner=act[(*key,'milp_visible')]
                optimum={i for i in range(n) if int(winner['selected']) & (1<<i)}
                assert len(optimum)==opt and optimum<=eligible
                plans['milp_visible']=(optimum,active)
                for policy,(taken,queries) in plans.items():
                    r=act.pop((*key,policy))
                    compare(r,eligible=sum(1<<i for i in eligible),selected=sum(1<<i for i in taken),queries=len(queries))
                    assert r['checked'].split()==[f'{i}-{j}' for i,j in queries]
                    assert len(queries)==len(set(queries))<=int(r['cap'])
                    if policy!='independent':
                        assert all(e in queries and e not in blocked for e in active if set(e)<=taken)
                for split in ['gate','audit','shift']:
                    size=b if split=='gate' else c['audit_per_class']
                    d,before,left,right,both,joint,y = split_info(z,split,size,n,ix)
                    allowed={i for i in eligible if d[i]==0}
                    bad={e for e,q in zip(E,joint) if set(e)<=allowed and (q.any() or e in blocked)}
                    best=max_count(allowed,bad)
                    oracle=ref.pop((*key,split))
                    compare(oracle,eligible=len(eligible),eligible_edges=len(active),visible_conflicts=len(blocked),
                            milp_visible=opt,also_pass_single=len(allowed),milp_both=best)
                    assert float(oracle['lp_visible'])>=opt and float(oracle['lp_both'])>=best
                    for e,q in zip(E,joint):
                        if e in active:
                            compare(edge.pop((*key,split,*e)),joint=q.sum(),first_alone=d[e[0]]>0,second_alone=d[e[1]]>0)
                    for name,(taken,q) in plans.items():
                        row = raw.pop((*key,split,name))
                        mask = np.array([i in taken for i in range(n)])
                        a=mask[u,None]; h=mask[v,None]
                        after=np.where(a,np.where(h,both,left),np.where(h,right,before))
                        lost=before & ~after & y
                        joint_lost=(a & h & joint)
                        assert not (joint_lost & ~lost).any()
                        single_count = np.count_nonzero(d[mask])
                        metrics=dict(chosen=len(taken),eligible=len(eligible),checks=len(q),full_opt=opt,conflicts=len(blocked),
                                     denied=len(E)*size,baseline_miss=(~before & y).sum(),final_miss=(~after & y).sum(),
                                     loss=lost.sum(),recovered=(~before & after & y).sum(),other=(lost&~joint_lost).sum(),
                                     joint=joint_lost.sum(),joint_batch=joint_lost.any(),strict_batch=joint_lost.any() and single_count==0,
                                     any_loss=lost.any(),single_failures=single_count,false_blocks=(after & ~y).sum(),
                                     base_false=(before & ~y).sum())
                        compare(row,**metrics)
                        assert row['shortfall']==('' if lost.any() else str(opt-len(taken)))
                        if n==8 and b==64:
                            counts[split,name].update({k:int(v) for k,v in metrics.items()})
    assert not any([model,admit,graph,act,ref,edge,raw])
    print('Independent reconstruction passed for',worlds,'world-size-gate combinations.')
    print('Audit record tuples repeated in training',overlap,'/',total,
          '(sensor observations generated separately).')
    print('Higher new thresholds',threshold,'/',c['seeds']*max(c['sizes']))
    names=['chosen','joint','joint_batch','strict_batch','loss','denied']
    print('n=8 gate=64',' '.join(names))
    for (split,policy),r in sorted(counts.items()):
        print(split,policy,*(r[k] for k in names))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True,type=Path)
    main(parser.parse_args().out)
