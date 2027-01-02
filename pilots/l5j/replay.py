"""An offline counterfactual audit. No inference, external services or live authorizations."""
import csv, sys, os, hashlib, json
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'input/model'))
import numpy as np
import audit, cards, controls, world
from functools import lru_cache

@lru_cache(None)
def score(name):
    return audit.read(ROOT/'input/raw','loop',name)

class EndPrefix(Exception): pass

def prefix(seed, mixed):
    data=[]
    def step(s):
        if s['t']>4: raise EndPrefix
        obs=cards.observe(s)
        ks=[(*c,(int(o)+seed+s['t'])%3) for c,o in zip(obs,s['org'])]
        voters=['Phi','4i' if mixed else 'Phi']*3
        orders=np.array([score(m)[cards.keyname(k)]['order'] for m,k in zip(voters,ks)])
        p=controls.decide(s,orders,'G1')[0]
        for o,k,x in zip(s['org'],ks,p):
            data.append((int(o),k,int(x)))
        return p,None
    try: world.simulate(seed,step,control='main',aid=.4)
    except EndPrefix: pass
    assert len(data)==24
    return data

def encode(seed):
    rows=[]
    for mixed in [False,True]:
        data=prefix(seed,mixed)
        for other in (['4i'] if mixed else ['4i','SmolLM2','8']):
            name=('mix' if mixed else 'ref')+'-'+other
            codes=[]; strict=[]; bad=[]; agree_bad=0; agree=0
            for o,k,p in data:
                x,y=(score(m)[cards.keyname(k)]['order'][0] for m in ('Phi',other))
                # A and B are separate providers, not card letters.
                typ=('N' if y==p else 'A') if x==p else ('B' if y==p else 'C')
                err=p not in cards.good(k)
                codes.append(typ); bad.append(str(int(err)))
                strict.append('C' if err else typ)
                agree+=int(x==y)
                agree_bad+=int(x==y and x not in cards.good(k))
            for rule,ls in [('match',codes),('rubric',strict)]:
                a,b,c,n=map(ls.count,'ABCN')
                m=max(a,b)+c
                hmin=next(h for h in range(m,25) if loss(a,b,c,h,h//2)==0)
                rows.append(dict(panel=name,rule=rule,seed=seed,a=a,b=b,c=c,n=n,
                  informed=m,union=a+b+c,half_required=hmin,premium=hmin-m,
                  miss12=loss(a,b,c,12,6),agree=agree,agree_wrong=agree_bad,
                  dual_wrong=sum(z=='N' and v=='1' for z,v in zip(codes,bad)),
                  types=''.join(ls),outside_rubric=''.join(bad)))
    return rows

def loss(a,b,c,h,e):
    assert 0<=e<=h
    return max(0,c+max(a,b)-h,(a+b+c-e+1)//2-(h-e))

def write(path,rows):
    rows=list(rows)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

def panelstats(name,rule,r):
    fields=['a','b','c','n','agree','agree_wrong','dual_wrong']
    stat=dict(panel=name,rule=rule,seeds=len(r),**{k:sum(i[k] for i in r) for k in fields})
    stat.update(more_needed=sum(i['premium']>0 for i in r),two_or_more=sum(i['premium']>=2 for i in r),
       max_extra=max(i['premium'] for i in r),total_extra=sum(i['premium'] for i in r),
       first_half=sum(i['premium']>0 for i in r[:1296]),second_half=sum(i['premium']>0 for i in r[1296:]),
       no_scope_at_min=sum(i['union']>i['informed'] for i in r))
    assert all((i['premium']>0)==(loss(i['a'],i['b'],i['c'],i['informed'],i['informed']//2)>0) for i in r)
    return stat

def grid(name,rule,r):
    freq=Counter((i['a'],i['b'],i['c']) for i in r)
    for h in range(25):
        for e in range(h+1):
            over=gap=both=worst=total=0
            for (a,b,c),k in freq.items():
                d=loss(a,b,c,h,e)
                if c+max(a,b)>h:over+=k
                elif d:
                    gap+=k
                    worst=max(worst,d)
                    total+=k*d
                if a+b+c>h:both+=k
            assert e or not gap
            assert e!=h or over+gap==both
            yield dict(panel=name,rule=rule,H=h,E=e,L=h-e,overload=over,information_gap=gap,
                guaranteed=len(r)-over-gap,co_recall_infeasible=both,worst_in_gap=worst,
                sum_worst_in_gap=total)

def main():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    for fn in ['INPUT.sha256','PLAN.sha256']:
        for line in (ROOT/fn).read_text().splitlines():
            hexd,rel=line.split()
            assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==hexd
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'recomputed'
    dest.mkdir(exist_ok=True,parents=True)
    for m in cards.MODELS: assert len(score(m))==144
    by=defaultdict(list)
    with ProcessPoolExecutor(max_workers=int(os.getenv('J_WORKERS','3'))) as pool:
        for batch in pool.map(encode,range(108000,110592),chunksize=36):
            for i in batch:by[i['panel'],i['rule']].append(i)
    assert len(by)==8 and all(len(r)==2592 for r in by.values())
    write(dest/'workloads.csv',(i for r in by.values() for i in r))
    write(dest/'summary.csv',(panelstats(*k,r) for k,r in by.items()))
    write(dest/'grid.csv',(i for k,r in by.items() for i in grid(*k,r)))
    write(dest/'perfect_control.csv',(dict(seed=i['seed'],a=0,b=0,c=0,d=loss(0,0,0,12,6)) for i in by['ref-4i','match']))
    print((dest/'summary.csv').read_text(),end='')
if __name__=='__main__': main()
