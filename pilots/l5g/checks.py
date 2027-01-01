"""Rebuild principal claims from world-level rows and the ID-level audit."""
from pathlib import Path
from statistics import mean
import csv,gzip,json,sys
from collections import defaultdict
from cards import MODELS,MAIN
from audit import read,write,aggregate
from world import events
from loop import keyfor
from itertools import combinations,product
import numpy as np

def get(fn):
    with open(fn) as f:return list(csv.DictReader(f))

def main(raw,out):
    book={m:read(raw,'loop',m) for m in MODELS}
    stats=[];shifts=[]
    for label,worlds,name in [('pilot','worlds','main'),('validation','wide_worlds','wide')]:
        rows=get(out/(worlds+'.csv'))
        bounds={int(x['seed']):x for x in get(out/('bound_'+label+'.csv'))}
        by=defaultdict(dict)
        for v in rows:
            i=int(v['seed']);arm=v['arm']
            assert i in bounds and arm not in by[i]
            by[i][arm]=v
            assert int(v['total'])==int(bounds[i]['urgent'])
            assert int(v['miss'])>=int(bounds[i]['miss_lb'])
            assert int(v['served'])+int(v['lost'])==int(v['generated'])
            assert abs(int(v['miss'])/int(v['total'])-float(v['L']))<1e-9
        assert set(bounds)==set(by)
        summary=get(out/(name+'.csv'))
        for entry in summary:
            name1=entry['arm']
            arms={'HOM':[m+'-G1' for m in MAIN],'HOM2':[m+'-G2' for m in MAIN],'ROT':[m+'-G1' for m in ['MIX','MIX1','MIX2']]}.get(name1,[name1])
            for k in ('L','Z','worst','ordinary','nonshock','pre_hhi','post_hhi','Zstrict'):
                avg=mean(float(z[a][k]) for z in by.values() for a in arms)
                assert abs(avg-float(entry[k]))<=2e-10
        for seed,z in by.items():
            for m in MAIN:
                v=z[m+'-G1'];u=z[m+'-G2']
                shifts.append(dict(dataset=label,model=m,seed=seed,Z1=v['Z'],Z2=u['Z'],miss1=v['miss'],miss2=u['miss'],
                         delta_miss=int(v['miss'])-int(u['miss']),delta_ordinary=(int(v['lost'])-int(v['miss']))-(int(u['lost'])-int(u['miss']))))
        stats.append(dict(dataset=label,worlds=len(by),trajectories=len(rows),lower_bound_positive=sum(int(x['miss_lb'])>0 for x in bounds.values()),
                          mean_lb=mean(float(x['L_lb']) for x in bounds.values()),mix_and_all_three=sum(all(int(v[a+'-G1']['Z']) for a in (*MAIN,'MIX')) for v in by.values()),
                          mix_only=sum(int(v['MIX-G1']['Z']) and all(not int(v[m+'-G1']['Z']) for m in MAIN) for v in by.values()),
                          mix_rescue_all=sum(not int(v['MIX-G1']['Z']) and all(int(v[m+'-G1']['Z']) for m in MAIN) for v in by.values()),
                          all_15_same_Z=sum(len({int(x['Z']) for x in v.values() if x['arm'] in [m+'-G1' for m in ('R1','R2','R3','PRE',*MODELS,'MIX','MIX1','MIX2')]+[m+'-G2' for m in MAIN]+['NONE-G3']})==1 for v in by.values())))
    write(out/'checks.csv',stats);write(out/'changes.csv',shifts)
    # Same world, t, and office options, across all policies on R1's trajectory.
    pairs=[];work=[];covered=set()
    with gzip.open(out/'trajectories.jsonl.gz','rt') as f:
        n=0
        for line in f:
            d=json.loads(line);n+=1
            trace=d['trace']
            assert len(trace)==15 and sum(len(b['lost']) for b in trace)==d['lost']
            assert len({i for b in trace for i in b['lost']})==d['lost']
            z,st=events(np.array(d['high']).reshape(12,6,5),np.array(d['missed']).reshape(12,6,5))
            assert z==d['zgrid'] and st==d['Zstrict']
            assert sum(map(sum,d['missed']))==d['miss']
            for tr in trace:
                assert tr['balances'][0]==sum(tr['balances'][1:])
                if tr['t']>12:continue
                s=tr['state'];meta=tr['meta'];keys=meta['cards']
                assert meta['certificate_gap']==0
                assert all(t<=u for r,c in zip(tr['used'],s['cap']) for t,u in zip(r,c))
                if d['person'] in MODELS:
                    covered.update(keys)
                    assert meta['ranks']==[book[d['person']][k]['order'] for k in keys]
                if d['arm']!='R1-G1':continue
                pool=s['pool']
                # Unconditional collision indicator over all 15 organization pairs, including Local/no lease.
                for kind,assign in [('same',[(m,m) for m in MAIN]),('distinct',[(u,v) for u,v in product(MAIN,repeat=2) if u!=v])]:
                    same=eligible=bundle=0
                    for i,j in combinations(range(6),2):
                        for u,v in assign:
                            a=book[u][keys[i]]['order'][0];b=book[v][keys[j]]['order'][0]
                            if a!=2 and b!=2:
                                eligible+=1
                                same+=int(pool[i][a]==pool[j][b]);bundle+=int(a==b)
                    pairs.append(dict(seed=d['seed'],t=tr['t'],kind=kind,den=15*len(assign),both=eligible,
                                      collision=same,profile=bundle,rate=same/(15*len(assign)),profile_rate=bundle/(15*len(assign))))
            work.append(dict(seed=d['seed'],arm=d['arm'],lost=d['lost'],Z=d['Z'],high=d['total'],miss=d['miss'],leases=sum(sum(a!=2 for a in t['choice']) for t in trace[:12])))
    assert n==len([*get(out/'worlds.csv')])==960
    write(out/'matched.csv',pairs)
    write(out/'matched_summary.csv',aggregate(pairs,['kind'],['rate','profile_rate','both','collision','den']))
    write(out/'trace_checks.csv',work)
    print('PASS',n,'trajectories; visited distinct homogeneous cards',len(covered))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
