"""Evaluate the effect of reordering one choice card before withdrawing a policy."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'model'))
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
import audit, cards, loop, controls, world
from functools import lru_cache
from itertools import product
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv, json
A=controls._ACT
I=np.arange(6)
X=((np.arange(64)[:,None]>>I)&1).astype(bool)
def word(p):return ''.join('ABL'[i] for i in p)
@lru_cache(None)
def table(m):return audit.read(ROOT/'raw','loop',m)
def ranks(s,m):
    keys=[loop.keyfor(s,c,i) for i,c in enumerate(cards.observe(s))]
    return keys,loop.ranking(s,m,keys,{m:table(m)} if m in cards.MODELS else {})
def visit(seed,m='4i',gate='G1',control='main',aid=.4,cut=13,sub=None,after='G3',shorten=None):
    states={}
    def step(s):
        t=s['t']
        states[t]=s
        if t==cut and sub is not None:return sub,None
        if t>cut and after=='G3':return controls.decide(s,None,'G3')[0],None
        return controls.decide(s,None if gate=='G3' else ranks(s,m)[1],gate)[0],None
    r=instrument.simulate(seed,step,control=control,aid=aid,trace=True,shorten=shorten)
    return states,r
def candidates(s,m='4i',gate='G1'):
    keys,b=ranks(s,m)
    first=controls.decide(s,b,gate)[0]
    yield -1,0,keys,b,first
    for i in range(6):
        for offset in (1,2):
            ks=keys.copy()
            ks[i]=(*ks[i][:4],(ks[i][4]+offset)%3)
            alt=b.copy()
            alt[i]=table(m)[cards.keyname(ks[i])]['order']
            p=first if np.array_equal(alt,b) else controls.decide(s,alt,gate)[0]
            yield i,offset,ks,alt,p
def feasible(s,acts):
    # Main topology. Each pool uses one bundle shape, common lease length.
    d=int(s['duration'][0,0]); pool=s['pool'][I,acts]
    cap=(s['free'][:d].min(0)//controls._PACK).min(1)
    return ((acts!=2).sum(1)<=s['max_new']) & np.all(np.stack([(pool==j).sum(1)<=cap[j] for j in range(3)]),axis=0)
def due_ids(q,idx,power,t,aid=.4):
    quota=int(power*aid); ids=[]
    for pr,deadline,uid,orig in q:
        if pr or deadline!=t or not power: break
        if orig!=idx:
            if quota<=0:continue
            quota-=1
        power-=1
        ids.append((uid,orig))
    return ids
def activity(s,old=(),aid=.4):
    # Return expiring service throughput tables for all jobs and outside origins.
    allc=np.zeros((6,3),int); other=np.zeros_like(allc)
    for i,idx in enumerate(s['org']):
        for a in range(3):
            done=due_ids(s['queues'][idx],idx,s['base'][i]+s['extra'][i,a],s['t'],aid)
            allc[i,a]=len(done); other[i,a]=sum(o not in old for _,o in done)
    return allc,other
def screen(s,p,aid=.4):
    f=controls.decide(s,None,'G3')[0]
    combo=np.where(X,f,p); ok=feasible(s,combo)
    score=activity(s,aid=aid)[0][I,combo].sum(1)
    return int(ok.all()),int(ok.all() and score.min()>=min(score[0],score[-1]))
def best(s,old=(),aid=.4):
    ok=feasible(s,A)
    a,b=activity(s,old,aid)
    return int(a[I,A[ok]].sum(1).max()),int(b[I,A[ok]].sum(1).max())
import instrument
