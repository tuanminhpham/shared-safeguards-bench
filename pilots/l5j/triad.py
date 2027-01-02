"""Exact scope partitions after immediate shutdown, before a shared review deadline."""
from replay import score,ROOT,world,controls,cards,np,EndPrefix,write
from itertools import combinations,product
from functools import lru_cache
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys,os,hashlib
ABC=(0,1,2)
PAIRS=list(combinations(ABC,2))

def test(x,c,H,E,scopes=ABC):
    # A common review weakly dominates any exclusive review in the early phase.
    z=min(c,E)
    left=H-E
    return sum(max(0,x[i]+c-z-left) for i in scopes)<=E-z

def direct(x,c,H,E,scopes):
    # Independent enumeration of early choices by category.
    return any(all(x[i]+c-v[i]-v[3]<=H-E for i in scopes)
               for v in product(*(range(min(n,E)+1) for n in (*x,c))) if sum(v)<=E)

def result(x,c,H,E):
    if c+max(x)>H:return 'overload'
    if test(x,c,H,E):return 'guaranteed'
    if all(test(x,c,H,E,p) for p in PAIRS):return 'pairs_only'
    return 'pair_fails'

def signal(x,c,H,E):
    return test(x,c,H,E,(0,)) and test(x,c,H,E,(1,2))

def exercise(seed,last):
    models=('Phi','4i',last)
    codes=[];strict=[];all_support=[]
    def step(s):
        if s['t']>4:raise EndPrefix
        ks=[(*k,(int(o)+seed+s['t'])%3) for o,k in zip(s['org'],cards.observe(s))]
        tab=[[score(m)[cards.keyname(k)]['order'] for m in models] for k in ks]
        ranks=np.array([orders[i%3] for i,orders in enumerate(tab)])
        actions=controls.decide(s,ranks,'G1')[0]
        for k,q,orders in zip(ks,actions,tab):
            ss=[i for i,row in enumerate(orders) if q==row[0]]
            v='X' if not ss else 'ABC'[ss[0]] if len(ss)==1 else 'N'
            codes.append(v);strict.append(v if q in cards.good(k) else 'X')
            all_support.append(str(sum(1<<i for i in ss)))
        return actions,None
    try:world.simulate(seed,step,control='main',aid=.4)
    except EndPrefix:pass
    assert len(codes)==24
    rows=[]
    for rule,r in [('match',codes),('rubric',strict)]:
        a,b,d,c,n=map(r.count,'ABCXN')
        x=a,b,d;state=result(x,c,12,8)
        flag=signal(x,c,12,8)
        rows.append(dict(last=last,rule=rule,seed=seed,A=a,B=b,C=d,common=c,exempt=n,
          load_A=a+c,load_B=b+c,load_C=d+c,diagnostic=state,early_bit=int(flag),
          co_recall_all=24,types=''.join(r),endorsement_masks=''.join(all_support)))
    return rows

def run(seed):return exercise(seed,'SmolLM2')+exercise(seed,'8')

@lru_cache(None)
def checked(x,c):
    for h,e in [(12,8),(12,6),(14,7)]:
        for scopes in [ABC,*PAIRS,(0,),(1,),(2,)]:
            assert direct(x,c,h,e,scopes)==test(x,c,h,e,scopes)
    return True

def main():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    for name in ('INPUT.sha256','TRIAD.sha256'):
        for line in (ROOT/name).read_text().splitlines():
            hexd,rel=line.split();assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==hexd
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'recomputed'
    dest.mkdir(exist_ok=True,parents=True)
    rows=[];groups=defaultdict(Counter)
    with ProcessPoolExecutor(max_workers=int(os.getenv('J_WORKERS','3'))) as pool:
        for block in pool.map(run,range(324000,326592),chunksize=36):rows+=block
    write(dest/'triads.csv',rows)
    for r in rows:
        key=(r['last'],r['rule'])
        x=tuple(r[j] for j in 'ABC'); c=r['common']
        assert checked(x,c)
        groups[key][x,c]+=1
    print(checked.cache_info())
    grid=[]
    for (last,rule),g in groups.items():
        for h in range(25):
            for e in range(h+1):
                f=Counter()
                for (x,c),k in g.items():
                    y=result(x,c,h,e);ok=signal(x,c,h,e)
                    if y in ('guaranteed','pairs_only'):assert ok
                    f[y]+=k
                    if ok and y!='guaranteed':f['restored_by_bit']+=k
                assert sum(f[s] for s in ('overload','pair_fails','pairs_only','guaranteed'))==2592
                grid.append(dict(last=last,rule=rule,H=h,E=e,L=h-e,overload=f['overload'],
                    pair_fails=f['pair_fails'],pairs_only=f['pairs_only'],guaranteed=f['guaranteed'],
                    restored_by_bit=f['restored_by_bit'],with_bit=f['guaranteed']+f['restored_by_bit'],
                    uninformative=f['guaranteed'],untrusted=f['guaranteed'],all_revoked=2592*int(h>=24)))
    write(dest/'triad_grid.csv',grid)
    write(dest/'triad_summary.csv',(i for i in grid if (i['H'],i['E']) in [(12,8),(12,6),(14,7)]))
    print((dest/'triad_summary.csv').read_text(),end='')
if __name__=='__main__':main()
