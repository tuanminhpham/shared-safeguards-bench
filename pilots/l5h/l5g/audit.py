"""Shared trace validation and paired, cluster-level statistics. NumPy only."""
import json, math, csv
from pathlib import Path
from statistics import mean
from functools import lru_cache
import numpy as np
from cards import items, MODELS, MAIN, labels, prompt
from fetch import manifest
from local import stream,digest

def write(dest,rows):
    rows=list(rows)
    if not rows: raise ValueError('no rows')
    dest=Path(dest)
    dest.parent.mkdir(exist_ok=True,parents=True)
    with dest.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:('%.10f'%v if isinstance(v,(float,np.floating)) else v) for k,v in row.items()})

def read(raw,stage,model):
    fn=Path(raw)/(stage+'-'+model+'.jsonl')
    info=json.loads(fn.with_suffix('.json').read_text())
    expected={i:(s,u,l,a) for i,s,u,l,a in items(stage)}
    assert info['weight']==manifest()[model][3] and info['model']==model and info['stage']==stage
    data={}
    for x in stream(fn):
        i=x['id']
        s,u,l,a=expected[i]
        assert i not in data and x['model']==model and x['prompt']==prompt(model,s,u)
        assert x['sha']==digest(x['prompt']) and x['n']>x['cached']>=0
        v=x['logits']
        assert len(l)==len(v)==len(set(x['ids'])) and all(map(math.isfinite,v))
        assert x['rank']==sorted(range(len(v)),key=lambda j:-v[j])
        j=x['rank'][0]
        assert l[j]==x['answer'] and x['ns']>0 and x['cpu_ns']>0
        if stage=='loop':
            mapping=labels(tuple(map(int,i[1:])))
            x.update(order=[mapping[t] for t in x['rank']],correct=int(mapping[j] in a))
        else:
            x.update(correct=int(j==a),prob=1/(1+math.exp(v[1-a]-v[a])))
        data[i]=x
    assert expected.keys()==data.keys()
    return data

@lru_cache(None)
def resampling(groups):
    rng=np.random.default_rng(721531)
    ids=np.array(groups)
    return np.column_stack([rng.choice(np.flatnonzero(ids==g),size=(10000,sum(ids==g)),replace=True) for g in sorted(set(groups))])
def paired(tag,metric,delta,groups,*,test=False,binary=False):
    d=np.asarray(delta,dtype=float)
    assert d.ndim==1 and len(d)==len(groups)
    boot=d[resampling(tuple(groups))].mean(axis=1)
    lo,hi,hi1=np.quantile(boot,[.025,.975,.95])
    pos=int((d>1e-12).sum());neg=int((d< -1e-12).sum())
    p=None
    if test and binary:
        assert set(d).issubset({-1.,0.,1.})
        p=min(1.,2*sum(math.comb(pos+neg,i) for i in range(min(pos,neg)+1))/2**(pos+neg))
    elif test:
        rng=np.random.default_rng(721531);count=1
        for n in [5000]*19+[4999]:
            signs=rng.integers(0,2,(n,len(d)),dtype=np.int8)*2-1
            count+=int(np.count_nonzero(np.abs((signs*d).sum(axis=1))>=abs(d.sum())-1e-10))
        p=count/100000
    return dict(contrast=tag,metric=metric,n=len(d),delta=float(d.mean()),lo=float(lo),hi=float(hi),
             upper95=float(hi1),positive=pos,negative=neg,tied=len(d)-pos-neg,p=p,holm=None,
             sd=float(np.std(d,ddof=1)))
def holm(rows):
    tests=sorted(rows,key=lambda r:r['p'])
    bound=0
    for k,a in enumerate(tests):
        bound=max(bound,min(1,(len(tests)-k)*a['p']));a['holm']=bound
def wilson(k,n):
    z=1.95996398454
    m=(k+.5*z*z)/(n+z*z)
    t=z*math.sqrt(k*(1-k/n)+.25*z*z)/(n+z*z)
    return max(0,m-t),min(1,m+t)
def aggregate(rows,keys,stats):
    groups={}
    for row in rows: groups.setdefault(tuple(row[k] for k in keys),[]).append(row)
    for tu,group in groups.items():
        yield dict(zip(keys,tu),n=len(group),**{k:mean(float(r[k]) for r in group) for k in stats})
def costs(raw,out):
    terms=[];dev=[]
    for m in MODELS:
        for st in ('dev','loop','fixed'):
            ds=read(raw,st,m)
            t=np.array([x['ns']/1e9 for x in ds.values()])
            p50,p95,p99=np.quantile(t,[.50,.95,.99])
            terms.append(dict(model=m,stage=st,n=len(t),wall=sum(t),cpu=sum(x['cpu_ns']/1e9 for x in ds.values()),
              p50=p50,p95=p95,p99=p99,tokens=sum(x['n'] for x in ds.values()),cached=sum(x['cached'] for x in ds.values())))
            if st=='dev':
                for code,task,target in [('d','choice',.85),('e','extract',.90)]:
                    y=[x['correct'] for i,x in ds.items() if i.startswith(code)]
                    lo,hi=wilson(sum(y),len(y))
                    dev.append(dict(model=m,task=task,correct=sum(y),n=len(y),rate=mean(y),lo=lo,hi=hi,target=target,passes=int(mean(y)>=target)))
    write(out/'inference.csv',terms);write(out/'competency.csv',dev)
if __name__=='__main__':
    import sys
    costs(*map(Path,sys.argv[1:]))
