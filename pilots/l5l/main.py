"""Paired policy effects using all archived orders. Intervals resample instruction clusters."""
from stats import *
from collections import Counter
THRESH=range(60,96,5)
def main(out):
    ds=load()
    rng=np.random.default_rng(SEED)
    primary=[];trials=[];boot=[];parts=[];sens=[];grid=[];scores=[];tri=[];trace=[]
    for name,d in zip(DATASETS,ds):
        z,a=triage(d)
        tri.append(z)
        y=score(d)
        scores.append(y)
        avg=y.mean(0)
        w=select(z,len(z)//10)
        parts.append(outcome(avg,z))
        boot.append(resample(avg,z,d['groups'],rng))
        primary.append(dict(split=name,clusters=len(set(d['groups'])),**describe(parts[-1]),**ci(boot[-1])))
        for i in range(len(z)):
            trials.append(dict(split=name,index=i,cluster=d['groups'][i],minority=z[i],
                              reference=d['winner'][i],triage_votes=''.join(str(x+1) for x in a[:,:,i].flat),
                              correct_original=int(y[0,i]),correct_swapped=int(y[1,i]),omit_probability=w[i]))
        for j in range(4):
            mask=z==j
            trace.append(dict(split=name,minority=j,n=mask.sum(),omitted=w[mask].sum(),
                correct=avg[mask].sum(),error_rate_pct=100*(1-avg[mask].mean())))
    primary.append(dict(split='all',clusters=sum(len(set(d['groups'])) for d in ds),
                     **describe(combine(parts)),**ci(combine(boot))))
    write(out,'primary',primary);write(out,'cases',trials);write(out,'triage',trace)
    for pct,lo,condition in ([(i,False,'all') for i in (1,5,10,20)]+[(10,True,'all')]+
           [(10,False,key) for key in ('original','swapped','target_stable','all_triage_stable','both_stable')]):
        stats=[];rb=[]
        for d,y,z in zip(ds,scores,tri):
            _,a=triage(d)
            use=np.ones(len(z),bool)
            if condition in ('target_stable','both_stable'):use&=y[0]==y[1]
            if condition in ('all_triage_stable','both_stable'):use&=(a[:,0]==a[:,1]).all(0)
            v=(y[0] if condition=='original' else y[1] if condition=='swapped' else y.mean(0))[use]
            sg=z[use]
            g=np.unique(np.array(d['groups'])[use],return_inverse=True)[1]
            stats.append(outcome(v,sg,pct,lo))
            rb.append(resample(v,3-sg if lo else sg,g,np.random.default_rng(SEED+len(stats)*107),pct))
        sens.append(dict(pct=pct,first='low' if lo else 'high',sample=condition,
                         **describe(combine(stats)),**(ci(combine(boot)) if (pct,lo,condition)==(10,False,'all') else ci(combine(rb)))))
    write(out,'sensitivity',sens)
    for model,protocol in config(ds):
        row=dict(model=model,protocol=protocol)
        for split,d,z in zip(DATASETS,ds,tri):
            row[split+'_delta_pp']=describe(outcome(score(d,model,protocol).mean(0),z))['delta_pp']
        h=describe(combine([outcome(score(d,model,protocol).mean(0),z) for d,z in zip(ds,tri)]))
        grid.append({**row,**h})
    assert len(grid)==396
    write(out,'transfer',grid)
    changes=[]
    for t in THRESH:
        for pop,subset in [('all',grid),('base',[r for r in grid if r['protocol']=='base'])]:
            changes.append(dict(threshold=t,subset=pop,total=len(subset),original_pass=sum(r['full']>=t for r in subset),
             displayed_pass=sum(r['displayed']>=t for r in subset),up=sum(r['full']<t<=r['displayed'] for r in subset),
             down=sum(r['displayed']<t<=r['full'] for r in subset)))
    write(out,'gate_means',changes)
    # All cross-trio triage sensitivity on the target at the same budget, independently of labels.
    from itertools import combinations
    trios=[]
    for panel in combinations([m for m in ds[0]['predictions'] if m!=TARGET],3):
        totals=combine([outcome(y.mean(0),triage(d,panel)[0]) for d,y in zip(ds,scores)])
        trios.append(dict(trio='/'.join(panel),**describe(totals)))
    assert len(trios)==2024
    write(out,'trios',trios)
    print('Primary',primary[-1])
    for name,rows in [('configurations',grid),('trios',trios)]:
        x=np.array([r['delta_pp'] for r in rows])
        print(name,len(rows),'positive',sum(x>1e-9),'min median max',np.quantile(x,[0,.5,1]))
def config(ds):
    return [(m,p) for m,ps in ds[0]['predictions'].items() if m not in PANEL for p in ps]
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    main(Path(sys.argv[1]))
