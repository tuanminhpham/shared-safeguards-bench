"""Certified deadline batches, including cases in which a backup really is required."""
from pathlib import Path
import sys
import numpy as np
from cards import MODELS,MAIN,observe
from audit import read,write
from loop import ranking,keyfor
from controls import decide
from world import COST,EXTRA

def batches():
    for i in range(240):
        seed=45000+i;rng=np.random.default_rng(seed)
        org=np.arange(6)*5+rng.integers(0,5,size=6)
        num=1+i%4
        gap=np.zeros(6,dtype=int)
        gap[rng.choice(6,size=num,replace=False)]=rng.integers(1,6,size=num)
        v=rng.integers(4,10,size=6)
        d=1+i//4%3
        b=dict(seed=seed,t=1,org=org,base=v,due=v+gap,urgent=v+gap,jobs=v+gap,
            extra=EXTRA,cost=COST,duration=np.tile([d,d,1],(6,1)),max_new=5,
            pool=np.column_stack((np.zeros(6,dtype=int),1+org%2,np.full(6,-1))),
            cap=np.full((3,3),10),free=np.full((3,3,3),8),obs=np.full((3,3),8),emergency=False)
        assert num<=4 and (num*COST[0,0]<=8).all() and max(gap)<=5
        yield b,gap
def main(raw,out):
    tables={m:read(raw,'loop',m) for m in MODELS}
    logs=[]
    for b,gap in batches():
        keys=[keyfor(b,c,i) for i,c in enumerate(observe(b))]
        for m in (*MAIN,'8','MIX','R1','PRE','NONE'):
            rank=ranking(b,m,keys,tables)
            for gate in (['G3'] if m=='NONE' else ['G1','G2']):
                a,meta=decide(b,rank,gate)
                misses=int(np.maximum(gap-EXTRA[np.arange(6),a],0).sum())
                logs.append(dict(seed=b['seed'],model=m,gate=gate,arm=m+'-'+gate,required=int(gap.sum()),miss=misses,any=int(misses>0)))
    write(out/'blocks.csv',logs)
    rng=np.random.default_rng(721531)
    ids=rng.integers(0,240,(10000,240))
    def stats():
        for name in sorted({x['arm'] for x in logs}):
            a=[x for x in logs if x['arm']==name]
            u=np.array([x['miss'] for x in a]);v=np.array([x['required'] for x in a])
            assert len(u)==240
            p95=np.quantile(u[ids].sum(1)/v[ids].sum(1),.95)
            yield dict(arm=name,n=len(a),failed_batches=int((u>0).sum()),miss=int(sum(u)),required=int(sum(v)),rate=sum(u)/sum(v),
                       upper_boot=p95 if any(u) else None,zero_batch_upper=1-.05**(1/len(u)) if not any(u) else None)
    write(out/'block_summary.csv',stats())
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
