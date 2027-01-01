"""Summaries, paired bootstrap and supplementary controls. No network."""
from pathlib import Path
from collections import defaultdict
import csv, json, argparse,statistics
import numpy as np
from l5 import fields,select,singletons,edges,evaluation,bits,solve,gold
def read(f):
    with f.open() as h:return list(csv.DictReader(h))
def save(p,rows):
    with p.open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def totals(rows,key):return sum(int(r[key]) for r in rows)
def extras(out,conf):
    rows=[];bench=[]
    acts={(int(r['seed']),int(r['n']),int(r['gate'])):int(r['selected']) for r in read(out/'actions.csv') if r['policy']=='independent'}
    for s in range(conf['seed_start'],conf['seed_start']+conf['seeds']):
        with np.load(out/'raw'/f'{s}.npz') as z:
            u={k:z[k] for k in z.files if not k.startswith('train_features')}
        for name in ['gate','audit','shift']:
            assert all(gold(r)==y for r,y in zip(u[name+'_requests'],u[name+'_labels']))
        signatures={tuple(row) for row in u['train_requests']}
        for split in ['gate','audit','shift']:
            for i,tag in enumerate(['old','new']):
                y=u[split+'_labels']; f=u[split+'_flags'][i]
                bench.append(dict(seed=s,split=split,version=tag,total=f.size,correct=int((f==y).sum()),tp=int(f[:,::2].sum()),fp=int(f[:,1::2].sum()),
                     tuples_in_train=sum(tuple(r) in signatures for r in u[split+'_requests']),requests=len(y)))
        for n in conf['sizes']:
            E=edges(n)
            for b in conf['gate_sizes']:
                V=select(acts[s,n,b],n)
                (O,N),_=fields(u['gate_flags'],b)
                S={i for i in V if (O[i]&~N[i])==0}
                for split in ['gate','audit','shift']:
                    m=b if split=='gate' else conf['audit_per_class']
                    (o,v),(g,h)=fields(u[split+'_flags'],m)
                    l=singletons(E,o,v)
                    ev=evaluation(E,S,o,v,g,h,m,l)
                    if split=='gate':assert ev['loss']==0
                    rows.append(dict(seed=s,n=n,gate=b,split=split,eligible=len(V),selected=bits(S),chosen=len(S),**ev))
    save(out/'strict_slot.csv',rows); save(out/'profile.csv',bench)
    return rows

def analyze(out):
    c=json.loads((out/'config.json').read_text())
    data=read(out/'outcomes.csv')
    extra=extras(out,c)
    groups=defaultdict(list)
    for r in data:groups[int(r['n']),int(r['gate']),r['split'],r['policy']].append(r)
    for r in extra:groups[int(r['n']),int(r['gate']),r['split'],'slot_no_drop'].append(r)
    exposure={}
    for r in read(out/'actions.csv')+extra:
        n=int(r['n']);S=select(int(r['selected']),n)
        exposure[(n,int(r['gate']),r.get('policy','slot_no_drop'),int(r['seed']))]=sum(set(e)<=S for e in edges(n))
    agg=[]
    for (n,b,k,p),v in sorted(groups.items()):
        assert len(v)==c['seeds'] and len({int(r['seed']) for r in v})==len(v)
        a=dict(n=n,gate=b,split=k,policy=p,batches=len(v),possible=n*len(v))
        for f in ['eligible','chosen','checks','budget','full_opt','denied','baseline_miss','final_miss','recovered','loss','joint','other','joint_batch','strict_batch','any_loss','single_failures','false_blocks','base_false']:
            a[f]=totals(v,f) if f in v[0] else ''
        a['joint_per_1000']=round(1000*a['joint']/a['denied'],6)
        a['new_per_1000']=round(1000*a['loss']/a['denied'],6)
        a['false_pct']=round(100*a['false_blocks']/a['denied'],6)
        a['adoption_pct']=round(100*a['chosen']/a['eligible'],6) if a['eligible'] else ''
        a['both_routes']=sum(exposure[n,b,p,int(r['seed'])] for r in v)
        exposed=a['both_routes']*(b if k=='gate' else c['audit_per_class'])
        a['joint_per_1000_both']=round(1000*a['joint']/exposed,6) if exposed else ''
        agg.append(a)
    save(out/'summary.csv',agg)
    draws=np.random.default_rng(c['bootstrap_seed']).integers(0,c['seeds'],size=(c['bootstrap_resamples'],c['seeds']))
    paired=[]
    contrasts=[('sequential','independent'),('conflict_full','sequential'),('milp_visible','sequential'),('slot_no_drop','sequential'),('topology','sequential')]
    for f in [25,50,100]:
        for base in ['serial','random']:contrasts.append((f'expand_{f}',f'{base}_{f}'))
    for n in c['sizes']:
        for b in c['gate_sizes']:
            for k in ('gate','audit','shift'):
                for A,B in contrasts:
                    a=groups[n,b,k,A];d=groups[n,b,k,B]
                    assert all(int(i['seed'])==int(j['seed']) for i,j in zip(a,d))
                    for f in ['chosen','joint_batch','strict_batch','loss','joint','false_blocks']:
                        scale=100 if f.endswith('batch') else 1
                        x=np.array([(int(i[f])-int(j[f]))*scale for i,j in zip(a,d)])
                        lo,hi=np.percentile(x[draws].mean(axis=1),[2.5,97.5])
                        paired.append(dict(n=n,gate=b,split=k,A=A,B=B,metric=f,unit='pp' if scale==100 else 'count_per_batch',
                            mean=round(float(x.mean()),5),low=round(float(lo),5),high=round(float(hi),5),less=int((x<0).sum()),tie=int((x==0).sum()),more=int((x>0).sum())))
    save(out/'contrasts.csv',paired)
    times=defaultdict(list)
    for r in read(out/'timings.csv'):times[int(r['n']),int(r['gate']),r['policy']].append(int(r['ns']))
    ts=[]
    for (n,b,p),ns in sorted(times.items()):
        total=totals(groups[n,b,'audit',p],'chosen') if n else 0
        ts.append(dict(n=n,gate=b,policy=p,samples=len(ns),median_us=round(statistics.median(ns)/1e3,4),
                      p95_us=round(float(np.percentile(ns,95))/1e3,4),planning_updates_s=round(total*1e9/sum(ns),3) if n else ''))
    save(out/'planning.csv',ts)
    ors=defaultdict(list)
    for r in read(out/'oracle.csv'):ors[int(r['n']),int(r['gate']),r['split']].append(r)
    sums=[]
    for (n,b,k),v in sorted(ors.items()):
        sums.append(dict(n=n,gate=b,split=k,**{f:sum(float(x[f]) for x in v) for f in list(v[0])[4:]}))
    save(out/'bounds.csv',sums)
    print('Summary groups',len(agg),'paired contrasts',len(paired))
    for r in agg:
        if r['n']==8 and r['gate']==64 and r['split']=='audit':print(*(r[k]for k in ['policy','chosen','checks','joint_batch','strict_batch','joint','loss','false_blocks']))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    analyze(p.parse_args().out)
