"""Secondary simulations. One label restoration is shared by all downstream settings."""
from main import *
DRAWS=2000
GRID=list(THRESH)
def masks(ds,rng):
    # Without replacement within each source split. The selector sees no target votes or labels.
    groups={k:[] for k in ('triage','random','reserve','drop','placebo','priority')}
    for d in ds:
        z=triage(d)[0]
        n=len(z);k=n//10
        def choose(cost):
            mask=np.zeros((DRAWS,n),dtype=bool)
            np.put_along_axis(mask,np.argpartition(cost,k-1,axis=1)[:,:k],True,axis=1)
            assert (mask.sum(1)==k).all()
            return mask
        def noise():return rng.random((DRAWS,n))
        picked=choose(noise()-z)
        random_drop=choose(noise())
        reserve=choose(noise())
        drop=choose(noise()-z+reserve*8)
        placebo=choose(noise()+reserve*8)
        assert not (reserve&(drop|placebo)).any()
        for key,data in zip(groups,(picked,random_drop,reserve,drop,placebo,noise())):
            groups[key].append(data)
    return {k:np.concatenate(v,axis=1) for k,v in groups.items()}

def main(out):
    rng=np.random.default_rng(SEED+1)
    ds=load();cfg=config(ds)
    y=np.stack([np.concatenate([score(d,m,p).mean(0) for d in ds]) for m,p in cfg],axis=1)
    assert y.shape==(1030,396)
    # Scores are on a half-point grid. Compare integers against exact % cutoffs.
    N,C=y.shape; K=sum(len(d['winner'])//10 for d in ds);n=N-K
    buckets=masks(ds,rng)
    original=y.sum(0)
    half=(y==0.5).astype(float)
    idx=cfg.index((TARGET,'base'))
    scores={k:original-z.astype(float)@y for k,z in buckets.items() if k!='priority'}
    first=np.flatnonzero(buckets['triage'][0])
    proof=[];all_id=[(name,i) for name,d in zip(DATASETS,ds) for i in range(len(d['winner']))]
    for j,i in enumerate(first):
        proof.append(dict(split=all_id[i][0],index=all_id[i][1],position=i,correct=y[i,idx]))
    write(out,'first_mask',proof)
    draws=[];shifts=[];passes=[]
    for name,label,baseline,denom in [('triage','omit',original,N),('random','random',original,N),
            ('drop','substitute',scores['reserve'],n),('placebo','random_substitute',scores['reserve'],n)]:
        value=scores[name]
        delta=(value/n-baseline/denom)*100
        base=np.broadcast_to(baseline,value.shape)
        a,b=np.percentile(delta[:,idx],[2.5,97.5])
        shifts.append(dict(policy=label,n_before=denom,n_after=n,mean_before=100*base[:,idx].mean()/denom,
              mean_after=100*value[:,idx].mean()/n,avg_pp=delta[:,idx].mean(),draw_p025=a,draw_p975=b,
              positive_pct=100*np.mean(delta[:,idx]>1e-10),mean_settings_improved=np.mean((delta>1e-10).sum(1))))
        for t in GRID:
            old=base*100>=denom*t
            new=value*100>=n*t
            up=((~old)&new).sum(1);dn=(old&(~new)).sum(1)
            passes.append(dict(policy=label,threshold=t,before=old.sum(1).mean(),after=new.sum(1).mean(),
                mean_up=up.mean(),mean_down=dn.mean(),median_up=np.median(up),min_up=up.min(),max_up=up.max(),
                p_at_least_one=np.mean(up>=1),p_at_least_five=np.mean(up>=5)))
            if t==75:
                for i,(m,p) in enumerate(cfg):
                    draws.append(dict(policy=label,model=m,protocol=p,up_pct=100*np.mean((~old[:,i])&new[:,i]),
                       down_pct=100*np.mean(old[:,i]&(~new[:,i])),mean_delta=delta[:,i].mean()))
    write(out,'simulation',shifts);write(out,'gates',passes);write(out,'decisions75',draws)
    # Missing labels only. The paired votes survive on every omitted record.
    ranked=np.argsort(buckets['priority']+2*(~buckets['triage']),axis=1)[:,:K]
    table=[]
    for b in (0,10,51,102):
        remaining=np.zeros((DRAWS,N),dtype=bool)
        np.put_along_axis(remaining,ranked[:,b:],True,axis=1)
        assert np.all(remaining<=buckets['triage']) and np.all(remaining.sum(1)==K-b)
        unresolved=remaining.astype(float)
        have=original-unresolved@y
        known=unresolved@half
        for policy,extra in [('ids_only',0),('paired_votes',known*.5)]:
            lower=have+extra
            upper=have+(K-b)-extra
            assert np.all(lower<=original) and np.all(upper>=original)
            for t in GRID:
                full=original*100>=t*N
                ok=lower*100>=t*N;fail=upper*100<t*N
                assert not (ok&(~full)).any() and not (fail&full).any()
                table.append(dict(method=policy,labels_recovered=b,threshold=t,
                    original_pass=int(full.sum()),safe_pass=ok.sum(1).mean(),
                    safe_fail=fail.sum(1).mean(),undecided=(~(ok|fail)).sum(1).mean(),
                    false_pass=0,false_fail=0,mean_width_pp=100*np.mean(upper-lower)/N))
    write(out,'recovery',table)
    print('Simulations:',DRAWS,'paired masks. Shared audit budget =',K)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    main(Path(sys.argv[1]))
