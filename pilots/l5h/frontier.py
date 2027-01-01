"""Extra measurements at the same history. Only the original choice advances time."""
from audit_h import *
import observed_world
from itertools import product
G=controls._ACT
I=np.arange(6)
def affected(s,p,f,available,served,valid,hardlimit):
    # Best score that a target can obtain by choosing its own fallback or Local.
    # Every other office keeps its original choice.
    cand=np.where(X,f,p)
    count=usage(cand,s)
    bad=(count>available).any(1)
    assert not bad[0] and not bad[-1]
    serious=(count[:,:3]>hardlimit).any(1)
    # Non-targets cannot be changed. Rejected leases must use Local.
    demand=served[I,cand]
    base=demand.sum(1)
    floor=min(base[0],base[-1])
    deficit=floor-base
    if bad.any():
        ids=np.flatnonzero(bad)
        sub=cand[ids]
        best=np.zeros(len(ids),dtype=int)
        for j,m in enumerate(ids):
            options=valid[((valid==cand[m])|((valid==2)&X[m])).all(1)]
            best[j]=served[I,options].sum(1).max()
        deficit[ids]=floor-best
    # For the demanding test, any new schedule for ALL SIX is allowed.
    # The unchanged jobs outside the active set are identical.
    over=base>served[I,valid].sum(1).max() if bad.any() else np.zeros(64,bool)
    assert not (over&~bad).any()
    causes=bad&(deficit>0)
    singles=(K==1)
    # A trusted broker can extend the switch to additional offices.
    # It never restores revoked authority. Only whole batches execute.
    allowed=(~bad)&(base>=floor)
    additional=np.where(SUP & allowed[None,:], K[None,:]-K[:,None],7).min(1)
    assert (additional<7).all() and (additional[-1]==additional[0]==0)
    return dict(needs=int((additional>0).sum()),needs1=int((additional==1).sum()),
      needs2=int((additional==2).sum()),needs3=int((additional==3).sum()),
      needs4=int((additional==4).sum()),needs5=int((additional==5).sum()),
      extra_max=int(additional.max()),extra_sum=int(additional.sum()),
      full=int(((K+additional==6)&(K<6)).sum()),bad=int(bad.sum()),physical=int(serious.sum()),single=int(bad[singles].sum()),psingle=int(serious[singles].sum()),
      lost=int(causes.sum()),no_single_loss=int(not (deficit[singles]>0).any()),excess=int(np.maximum(0,deficit[bad]).sum()),
      bigger=int((deficit>0).sum()),irreducible=int(over.sum()),
      ex_mask=int(np.argmax(deficit*bad)),ex_loss=int((deficit*bad).max()),both=int(floor==sum(s['due'])),
      first=int(base[0]),last=int(base[-1]),before=int(sum(s['due'])),hard_over=int((serious&over).sum()),
      budget_only=int((bad&~serious).sum()),missed_hard=int((serious&causes).sum()),
      joint_only=int(over.any() and not over[singles].any()))
def one(seed):
    # Shared prefix of 4i-G1 for the local contrasts. Foreign job limits only
    # enter the offline measurement, never the choice, forecast or controller.
    for m in ('4i','Phi','SmolLM2','8'):
        if m not in TAB:TAB[m]=audit.read(LIB/'raw','loop',m)
    rows=[]
    def step(s):
        keys=[loop.keyfor(s,c,i) for i,c in enumerate(cards.observe(s))]
        f,info=controls.decide(s,None,'G3')
        # In a regular round prior leases can exceed the regular reserve limit.
        # Use exact physical limits from audit_h for the base arm. The clip in
        # this independent pass is corrected below via the running ledger.
        limits=np.r_[resource(s),5]
        valid=G[(usage(G,s)<=limits).all(1)]
        assert len(valid)==info['feasible_count']
        c=s['base'][:,None]+s['extra']
        foreign=s['foreign_due'][:,None]
        served=np.minimum(c,s['due'][:,None]-foreign+np.minimum(foreign,(0.4*c).astype(int)))
        for person,gate in [('4i','G1'),('4i','G2'),('R1','G1'),('Phi','G1'),('8','G1'),('PRE','G1'),('SmolLM2','G1')]:
            ranks=loop.ranking(s,person,keys,TAB)
            p,meta=controls.decide(s,ranks,gate)
            if gate=='G2':assert meta['objective'][:4]==info['objective'][:4]
            data=affected(s,p,f,limits,served,valid,5-used[s["t"]-1])
            rows.append(dict(seed=seed,t=s['t'],person=person,gate=gate,start=actions(p),fallback=actions(f),**data))
            if (person,gate)==('4i','G1'):
                first=p
                expected.append(int(s['due'].sum()-served[I,p].sum()))
                orgs.append(s['org'].tolist())
        used[s['t']-1:s['t']-1+int(s['duration'][0,0])]+=usage(first[None],s)[0,:3]
        return first,None
    expected=[];orgs=[];used=np.zeros((16,3),int)
    base=observed_world.simulate(seed,step,trace=True)
    # The predicted due loss is cross-checked by accounting for all jobs lost at
    # the six active sites, using the simulator's realized queues.
    assert expected==[t['due_lost_active'] for t in base['trace'][:12]]
    return rows,base['Z'],base['miss']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    out=Path(sys.argv[2])
    fresh=len(sys.argv)>3 and sys.argv[3]=='new'
    seeds=range(90018,92610) if fresh else range(27000,28296)
    filename='new.csv' if fresh else 'matched.csv'
    with (out/'wide.csv').open() as z:
        existing={(int(r['seed']),int(r['t'])):r for r in csv.DictReader(z) if r['person']=='4i' and r['gate']=='G1'}
    with (LIB/'results/wide_worlds.csv').open() as z:
        ref={int(r['seed']):(int(r['Z']),int(r['miss'])) for r in csv.DictReader(z) if r['arm']=='4i-G1'}
    with ProcessPoolExecutor(int(sys.argv[1])) as ex,(out/filename).open('w',newline='') as f:
        w=None
        for rows,Z,miss in ex.map(one,seeds,chunksize=3):
            if not fresh:assert ref[rows[0]['seed']]==(Z,miss)
            if w is None:
                w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
                w.writeheader()
            for r in rows:
                if fresh:continue
                old=existing[r['seed'],r['t']]
                if (r['person'],r['gate'])==('4i','G1'):
                    assert (r['start'],r['fallback'],r['bad'],r['physical'])==(old['start'],old['fallback'],int(old['conflict']),int(old['hard']))
            w.writerows(rows)
    print(filename,len(seeds),"worlds completed and active deadlines checked",flush=True)
