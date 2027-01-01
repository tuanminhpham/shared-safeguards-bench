"""Post hoc diagnostic. Enumerate all subsets at n=8, gate=64. No holdout-aware selection."""
import argparse,csv,itertools
from collections import defaultdict
from pathlib import Path
import numpy as np
def load(p):
    with p.open() as f:return [r for r in csv.DictReader(f) if r['n']=='8' and r['gate']=='64']
def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main(d):
    outcomes={(r['seed'],r['policy']):int(r['joint']) for r in load(d/'outcomes.csv') if r['split']=='audit'}
    data=defaultdict(dict);bad=defaultdict(set)
    for r in load(d/'graph.csv'):
        if int(r['conflict']):bad[r['seed']].add((1<<int(r['i']))|(1<<int(r['j'])))
    for r in load(d/'audit_edges.csv'):
        if r['split']=='audit':data[r['seed']][(1<<int(r['i']))|(1<<int(r['j']))]=int(r['joint'])
    rows=[];groups=defaultdict(list)
    for a in load(d/'actions.csv'):
        p=a['policy']
        if p not in ('sequential','expand_50','conflict_full','milp_visible','serial_50','random_50','topology'):continue
        seed=a['seed'];eligible=int(a['eligible']);S=int(a['selected']);k=S.bit_count()
        E=data[seed]
        def edges(x):return [ij for ij in E if x&ij==ij]
        t=len(edges(S));obs=sum(E[e] for e in edges(S))
        assert obs==outcomes[seed,p] and not bad[seed].intersection(edges(S))
        vals=defaultdict(list)
        for nodes in itertools.combinations([i for i in range(8) if eligible>>i&1],k):
            m=sum(1<<i for i in nodes);F=edges(m);j=sum(E[e] for e in F)
            for ok,tag in [(True,'k'),(not bad[seed].intersection(F),'k_gate')]:
                if ok:
                    vals[tag].append(j)
                    if len(F)==t:vals[tag+'_exposure'].append(j)
        for tag,v in sorted(vals.items()):
            assert v and obs in v
            avg=sum(v)/len(v)
            r=dict(seed=seed,policy=p,match=tag,k=k,exposure=t,subsets=len(v),observed=obs,expected=avg,delta=obs-avg)
            rows.append(r);groups[p,tag].append(r)
    write(d/'matched.csv',rows)
    out=[];idx=np.random.default_rng(1409).integers(0,40,size=(5000,40))
    for (p,tag),v in sorted(groups.items()):
        assert len(v)==len(set(r['seed'] for r in v))==40
        vals=np.array([r['delta'] for r in v]);lo,hi=np.percentile(vals[idx].mean(axis=1),[2.5,97.5])
        out.append(dict(policy=p,match=tag,worlds=len(v),nonunique=sum(r['subsets']>1 for r in v),
         observed=sum(r['observed'] for r in v),expected=round(sum(r['expected'] for r in v),5),
         mean_delta=round(vals.mean(),5),low=round(lo,5),high=round(hi,5)))
    write(d/'matched_summary.csv',out)
    print('Exact subset enumeration at n=8, gate=64, audit.',len(rows),'rows')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);main(ap.parse_args().out)
