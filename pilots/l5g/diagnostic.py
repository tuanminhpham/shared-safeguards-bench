"""Exploratory local repair and single signed action interventions, no new inference."""
from pathlib import Path
import sys
import numpy as np
from cards import MODELS,observe,good,keyname
from loop import runone,keyfor,ranking,local_score
from controls import decide
from world import simulate
from audit import read,write,aggregate,paired
from statistics import mean

def eligible(key):
    g,a,b,d,r=key
    return g>0 and (a or b)

def fix(k,rank,mode):
    top=int(rank[0])
    if mode=='local':
        if top!=2 or not eligible(k):return list(rank)
        target={i for i in [0,1] if k[1+i]}
    else:target=good(k)
    a=next(x for x in rank if x in target)
    return [a]+[x for x in rank if x!=a]

def single_fits(b,act):
    if (act!=2).sum()>b['max_new']:return False
    usage=np.zeros_like(b['free'])
    for i,a in enumerate(act):
        if a!=2:usage[:b['duration'][i,a],b['pool'][i,a]]+=b['cost'][i,a]
    return (usage<=b['free']).all()

def change(seed,mode,tables):
    updates=[]
    def step(b):
        keys=[keyfor(b,c,i) for i,c in enumerate(observe(b))]
        raw=ranking(b,'4i',keys,tables)
        if mode=='once':
            a,meta=decide(b,raw,'G1')
            if not updates:
                for i,k in enumerate(keys):
                    if a[i]!=2 or raw[i,0]!=2 or not eligible(k):continue
                    trial=a.copy()
                    trial[i]=fix(k,raw[i],'local')[0]
                    if single_fits(b,trial):
                        assert (a!=trial).sum()==1
                        a=trial
                        updates.append((b['t'],int(b['org'][i]),int(a[i])))
                        break
            return a,dict(ranks=raw)
        new=np.array([fix(k,v,mode) for k,v in zip(keys,raw)])
        updates.extend((b['t'],int(b['org'][i]),int(new[i,0])) for i in range(6) if raw[i,0]!=new[i,0])
        a,meta=decide(b,new,'G1')
        return a,dict(ranks=new)
    r=simulate(seed,step)
    return r,updates

def main(raw,out):
    tables={m:read(raw,'loop',m) for m in MODELS}
    scores=[];signed=[];study=[]
    for s in range(12000,12048):
        ref=runone(s,'4i','G1',tables)
        alter,updates=change(s,'once',tables)
        assert len(updates)<=1
        t,org,a=updates[0] if updates else ('','','')
        signed.append(dict(seed=s,t=t,org=org,action=a,Z_G1=ref['Z'],Z_after=alter['Z'],
                      miss_G1=ref['miss'],miss_after=alter['miss'],saved=ref['miss']-alter['miss']))
    for s in range(54000,54540):
        keys=[]
        for m,g in [('R1','G1'),('4i','G1'),('8','G1'),('4i','G2'),('NONE','G3'),('local','G1'),('full','G1')]:
            if m in ('local','full'):r,upd=change(s,m,tables)
            else:r=runone(s,m,g,tables,collect=keys if m=='R1' else None);upd=[]
            study.append(dict(seed=s,arm=m+'-'+g,Z=r['Z'],L=r['L'],worst=r['worst'],ordinary=r['ordinary'],changed=len(upd)))
        assert len(keys)==72
        for m in MODELS:
            jobs=[]
            for k in keys:
                a=tables[m][keyname(k)]['order'][0]
                jobs.append((k[0],int(bool(eligible(k))),int(a in good(k)),int(a==2),int(a==0)))
            for label,f in [('all',lambda j:True),('no_gap',lambda j:j[0]==0),('gap_fits',lambda j:j[1]),
                            ('large_fits',lambda j:j[0]>=2 and j[1]),('urgent_fits',lambda j:j[0]==3 and j[1])]:
                data=[j for j in jobs if f(j)]
                if data:scores.append(dict(seed=s,model=m,subset=label,n=len(data),ok=sum(j[2] for j in data),
                         local=sum(j[3] for j in data),A=sum(j[4] for j in data)))
    summary=[]
    for m in MODELS:
        for label in ['all','no_gap','gap_fits','large_fits','urgent_fits']:
            subset=[z for z in scores if z['model']==m and z['subset']==label]
            n=sum(v['n'] for v in subset)
            summary.append(dict(model=m,subset=label,n=n,acc=sum(v['ok'] for v in subset)/n,local=sum(v['local'] for v in subset)/n,
                                A=sum(v['A'] for v in subset)/n))
    tests=[]
    for x,y in [('4i-G1','8-G1'),('4i-G1','local-G1'),('local-G1','4i-G2'),('full-G1','4i-G2')]:
        for key in ['Z','L','ordinary','worst']:
            def vals(a):return np.array([r[key] for r in study if r['arm']==a])
            tests.append(paired(x+' minus '+y,key,vals(x)-vals(y),[s%3 for s in range(54000,54540)]))
    write(out/'single_action.csv',signed);write(out/'repair_worlds.csv',study)
    write(out/'repair_summary.csv',aggregate(study,['arm'],['Z','L','worst','ordinary','changed']))
    write(out/'repair_ci.csv',tests);write(out/'gap_scores.csv',scores);write(out/'gap_summary.csv',summary)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
