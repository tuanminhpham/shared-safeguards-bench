"""Independent conditional extension; compact logs, no new queries to an LLM."""
from pathlib import Path
from statistics import mean
import sys, json, math
import numpy as np
from cards import MODELS,MAIN
from audit import read,write,paired,holm,aggregate
from loop import runone,summaries,groupval,add_scores,MASK,MIX
ARMS=[(m,'G1') for m in (*MASK,*MODELS,*MIX)]+[(m,'G2') for m in MAIN]+[('NONE','G3')]
def main(raw,out):
    out.mkdir(exist_ok=True,parents=True)
    tables={m:read(raw,'loop',m) for m in MODELS}
    data=[];fixed=[]
    for s in range(27000,28296):
        keys=[]
        for m,g in ARMS:
            r=runone(s,m,g,tables,collect=keys if (m,g)==('R1','G1') else None)
            data.append({k:v for k,v in r.items() if isinstance(v,(int,float,str))})
        assert len(keys)==72
        add_scores(fixed,keys,MODELS,tables,s)
        if (s+1)%108==0:print('validated through',s,flush=True)
    write(out/'wide_worlds.csv',data);write(out/'wide_cards.csv',fixed)
    write(out/'wide.csv',summaries(data));write(out/'wide_strata.csv',summaries(data,('family',)))
    tests=[];multiple=[];changes=[];strata=[]
    groups=[r['family'] for r in data if r['arm']=='R1-G1']
    grid=[r['seed']%27 for r in data if r['arm']=='R1-G1']
    def add(name,key,d,do=False,binary=False):
        q=paired(name,key,d,groups,test=do,binary=binary)
        tests.append(q)
        if do and name!='H1':multiple.append(q)
        if do or key=='L':strata.append(paired(name,key,d,grid))
    def acc(m):return np.array([v['acc'] for v in fixed if v['model']==m])
    add('H4','Rstar_accuracy',acc('8')-acc('4i'),True)
    for name,x,y in [('H1','HOM','R1-G1'),('H3','HOM','MIX-G1'),('H4','8-G1','4i-G1'),('H6','4i-G1','4i-G2'),
                     ('rotated','HOM','ROT'),('H6-all','HOM','HOM2'),('4i-G2 vs G3','4i-G2','NONE-G3'),
                     ('pre vs 4i-G2','PRE-G1','4i-G2'),('R1 vs G3','R1-G1','NONE-G3')]+[(m+' vs MIX',m+'-G1','MIX-G1') for m in MAIN]:
        for k in ('Z','Zstrict','L','nonshock','worst','ordinary','pre_hhi','post_hhi','pre_collision','post_collision','changed','held'):
            u=groupval(data,x,k);v=groupval(data,y,k);d=u-v
            test=k=='Z' and name in ('H1','H3','H4','H6')
            add(name,k,d,test,name in ('H4','H6'))
            if k=='Z':
                changes.append(dict(contrast=name,x=x,y=y,mean_x=u.mean(),mean_y=v.mean(),both_one=int(((u==1)&(v==1)).sum()),
                    both_zero=int(((u==0)&(v==0)).sum()),positive=int((u>v).sum()),negative=int((u<v).sum()),equal=int((u==v).sum())))
    add('NI','worst',groupval(data,'4i-G2','worst')-groupval(data,'4i-G1','worst'))
    holm(multiple)
    write(out/'wide_tests.csv',tests);write(out/'wide_discordance.csv',changes);write(out/'wide_check27.csv',strata)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
