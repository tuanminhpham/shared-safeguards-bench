"""Offline feasibility audit of precomputed fallbacks. No network or new inference.
Run as documented in README.md. The original L5G policy is never changed.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
from pathlib import Path
import sys, csv, json, gzip, hashlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
LIB=HERE/'l5g'
sys.path.insert(0,str(LIB))
import controls, world, loop, audit, cards
BITS=np.arange(64)
X=((BITS[:,None]>>np.arange(6))&1).astype(bool)
K=X.sum(1)
SUP=(BITS[:,None]&BITS[None,:])==BITS[:,None]
TAB={}
def actions(x):
    return ''.join('ABL'[int(i)] for i in x)
def resource(s):
    # L5G main topology only. A uses P and B uses Q or S.
    assert (s['pool'][:,0]==0).all() and (s['pool'][:,1]>0).all()
    d=int(s['duration'][0,0])
    assert (s['duration'][:,:2]==d).all()
    cap=s['free'][:d].min(0)
    # Per-pool remaining whole contracts. The active lease limit is separate.
    cost=s['cost'][0,[0,1,1]]
    limits=(cap//cost).min(1)
    # In L5G previous bookings on a pool use the same vector as the next one.
    return limits
def usage(a,s):
    p=s['pool'][np.arange(6),a]
    return np.column_stack([(p==j).sum(-1) for j in range(3)]+[(a!=2).sum(-1)])
def contributions(a,s):
    p=s['pool'][np.arange(6),a]
    return np.stack([p==j for j in range(3)]+[a!=2],axis=-1)
def all_best(s,expected):
    # Independent assembly of the 729 candidates, then the published G3
    # forecast. Ignore only the hash-free deterministic last tie-break.
    A=controls._ACT
    ix=np.arange(6)
    ok=(usage(A,s)<=np.r_[resource(s),s['max_new']]).all(1)
    assert ok.sum()==expected['feasible_count']
    use=np.zeros((6,3,3,3,3),dtype=int)
    for i in range(6):
        for j in [0,1]:
            use[i,j,:s['duration'][i,j],s['pool'][i,j]]=s['cost'][i,j]
    left=s['free'][None,...]-use[ix,A].sum(1)
    assert np.array_equal(ok,(left>=0).all((1,2,3))&((A!=2).sum(1)<=s['max_new']))
    costs,worst,_=controls._project(s,left)
    risk=costs[0]+2*costs[1]+costs[2]+costs.max(0)
    floor=np.maximum((3*s['due']+4)//5-s['base']-s['extra'][ix,A],0).sum(1)
    for score,val in zip([floor,risk,worst,(A!=2).sum(1)],expected['objective'][:-1]):
        assert score[ok].min()==val
        ok&=score==val
    assert ok[expected['chosen_row']]
    return A[ok]
def check_pair(s,p,f,real,alts):
    lim=np.r_[resource(s),s['max_new']]
    rows=np.where(X,f,p); u=usage(rows,s)
    pool=(u[:,:3]>lim[:3]).any(1);count=u[:,3]>lim[3]
    hard=(u[:,:3]>real).any(1)
    bad=pool|count
    assert not bad[0] and not bad[-1] and not (hard&~pool).any()
    # For any one resource, all subsets can co-select each individual maximum.
    worst=(contributions(p,s)|contributions(f,s)).sum(0)
    assert (worst==u.max(0)).all()
    assert bad.any()==(worst>lim).any()
    # A tie-equivalent fallback with a different final row identifier?
    robust=((contributions(p,s)|contributions(alts,s)).sum(1)<=lim).all(1)
    best_distance=int((alts[robust]!=f).sum(1).min()) if robust.any() else -1
    # Minimum extra handovers needed for this mask. No requested handover is undone.
    more=np.where(SUP&(~bad)[None,:],K[None,:]-K[:,None],7).min(1)
    assert (more<7).all() and np.array_equal(more>0,bad)
    return dict(start=actions(p),fallback=actions(f),caps=''.join(map(str,lim)),hardcaps=''.join(map(str,real)),
      active=''.join(map(str,s['org']%5)),alt_count=len(alts),robust_alt=int(robust.sum()),
      cost=best_distance,conflict=int(bad.sum()),hard=int(hard.sum()),pool=int(pool.sum()),count=int(count.sum()),
      minimum=int(K[bad].min()) if bad.any() else 0,need_max=int(more.max()),need_sum=int(more.sum()),
      bad_masks='.'.join(map(str,BITS[bad])),hard_masks='.'.join(map(str,BITS[hard])),
      **{'k'+str(j):int(bad[K==j].sum()) for j in range(1,6)})
def compute(seed,person='4i',gate='G1',want=False):
    if person in cards.MODELS and person not in TAB:
        TAB[person]=audit.read(LIB/'raw','loop',person)
    used=np.zeros((16,3),dtype=int)
    rows=[]
    def step(s):
        t=s['t'];d=int(s['duration'][0,0])
        ranks=loop.ranking(s,person,[loop.keyfor(s,c,i) for i,c in enumerate(cards.observe(s))],TAB)
        p,meta=controls.decide(s,ranks,gate)
        f,gm=controls.decide(s,None,'G3')
        if gate=='G2':assert gm['objective'][:4]==meta['objective'][:4]
        real=5-used[t-1]
        assert np.array_equal(resource(s),np.maximum(0,real-int(not s['emergency'])))
        alts=all_best(s,gm)
        if gate=='G2':assert (alts==p).all(1).any()
        entry=check_pair(s,p,f,real,alts)
        rows.append(dict(seed=seed,t=t,person=person,gate=gate,d=d,emergency=int(s['emergency']),**entry))
        used[t-1:t-1+d]+=usage(p[None],s)[0,:3]
        return p,None
    base=world.simulate(seed,step,trace=want)
    return rows,base['Z'],base['miss']
def job(args):
    seed,m,g=args
    return (seed,m,g,*compute(seed,m,g))
def run(name,seeds,arms,table,cores,out):
    with (LIB/'results'/table).open() as z:
        reference={(int(r['seed']),r['arm']):(int(r['Z']),int(r['miss'])) for r in csv.DictReader(z)}
    with ProcessPoolExecutor(cores) as ex, (out/(name+'.csv')).open('w',newline='') as f:
        it=ex.map(job,[(seed,m,g) for seed in seeds for m,g in arms],chunksize=6)
        writer=None
        for seed,m,g,rows,Z,miss in it:
            assert (Z,miss)==reference[seed,m+'-'+g]
            if writer is None:
                writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
                writer.writeheader()
            writer.writerows(rows)
    print(name,'complete',flush=True)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    what=sys.argv[1];cores=int(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
    if what=='pilot':
        run('pilot',range(12000,12048),[(m,g) for m in ['4i','Phi','SmolLM2','8'] for g in ['G1','G2']]+[('R1','G1'),('PRE','G1')],'worlds.csv',cores,out)
    elif what=='wide':
        run('wide',range(27000,28296),[('4i','G1'),('4i','G2'),('R1','G1'),('Phi','G1')],'wide_worlds.csv',cores,out)
    else: raise SystemExit('Choose pilot or wide')
