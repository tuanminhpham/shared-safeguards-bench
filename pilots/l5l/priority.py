"""Post hoc audit ordering. No target label is used in choosing the recovery queue."""
from operations import *
from robust import subset

def queues(ds,cfg,sample):
    rng=np.random.default_rng(SEED+1)
    all_masks=masks(ds,rng)
    N=sum(len(d['winner']) for d in ds)
    flags=all_masks['triage']
    K=int(flags[0].sum())
    assert np.all(flags.sum(1)==K)
    index=np.nonzero(flags)[1].reshape(DRAWS,K)
    pri=np.take_along_axis(all_masks['priority'],index,axis=1)
    original=np.concatenate([triage(d)[0] for d in ds])
    stable=np.stack([np.concatenate([np.equal(*votes(d,m,p)) for d in ds]) for m,p in cfg],axis=1)
    counts=stable.sum(1)
    strategies={'random':0*counts,'disputes_first':-original,'disputes_last':original,
                'most_stable':-counts,'least_stable':counts}
    order={label:np.take_along_axis(index,np.argsort(pri+key[index],axis=1),axis=1)
           for label,key in strategies.items()}
    # Only now access reference labels for simulation and scoring.
    y=np.stack([np.concatenate([score(d,m,p).mean(0) for d in ds]) for m,p in cfg],axis=1)
    assert ((y!=.5)==stable).all()
    correct=np.where(stable,y,0)
    incorrect=np.where(stable,1-y,0)
    total=y.sum(0)
    rows=[];control={}
    for label,ids in order.items():
        for b in (10,51):
            rem=np.zeros((DRAWS,N))
            np.put_along_axis(rem,ids[:,b:],1,axis=1)
            lo=total-rem@correct
            hi=total+rem@incorrect
            width=(hi-lo).mean(1)*100/N
            for t in GRID:
                ok=100*lo>=N*t
                fail=100*hi<N*t
                wait=~(ok|fail)
                full=total*100>=t*N
                assert not (ok&~full).any() and not (fail&full).any()
                if label=='random':control[b,t]=wait.sum(1)
                diff=control[b,t]-wait.sum(1)
                rows.append(dict(sample=sample,policy=label,labels=b,threshold=t,
                     passes=ok.sum(1).mean(),failures=fail.sum(1).mean(),deferred=wait.sum(1).mean(),
                     fewer_pending=diff.mean(),better_draws=int((diff>0).sum()),worse_draws=int((diff<0).sum()),
                     mean_width_pp=width.mean(),incorrect_certified=0))
    return rows

if __name__=='__main__':
    ds=load()
    with (ROOT/'data/dedup.csv').open() as f:entries=list(csv.DictReader(f))
    dd=[subset(d,[int(r['index']) for r in entries if r['split']==s and r['unique_pair']=='1']) for d,s in zip(ds,DATASETS)]
    rows=queues(ds,config(ds),'all')+queues(dd,config(dd),'unique_pair')
    write(Path(sys.argv[1]),'priority',rows)
    print('Priority comparisons:',len(rows))
