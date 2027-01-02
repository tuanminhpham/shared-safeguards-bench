"""Synthetic L5G. No remote actions or model inference in this module.

The simulator discloses only a current decision state to the callback. All
external draws precede the callback. Round numbers are one based. IDs, pools
and organizations are zero based. Priority 0 is urgent. A job is represented
by (priority, deadline, uid, source). Transfer status follows from source.
"""
from functools import lru_cache
import numpy as np

N=30
REGIONS=6
SECTORS=5
H=12
COST=np.tile([[2,1,1],[1,2,1],[0,0,0]],(6,1,1))
EXTRA=np.tile([6,5,0],(6,1))
COST.setflags(write=False)
EXTRA.setflags(write=False)
CONTROLS=('main','normal','surplus','no_shock','no_surge','perfect','alt')


@lru_cache(maxsize=128)
def _schedule(seed, family, control):
    """External event tapes, generated before decisions, indexed by (t, org)."""
    if control not in CONTROLS or family not in (0,1,2):
        raise ValueError((family,control))
    # Arrays have different streams, including in counterfactuals.
    rng=lambda k: np.random.default_rng([seed,0x15A7,k])
    r=rng(0)
    order=r.permutation(6)
    shock=sorted(order[:int(r.integers(1,3))].tolist())
    until=int(r.integers(8,11))   # final impaired round
    duration=1+(seed//3)%3
    age=(seed//9 + seed%3)%3
    if control=='perfect':
        age=0
    if control in ('normal','no_shock'):
        shock=[]
    orgs=np.arange(6)*5 + (np.arange(H)[:,None]+rng(1).integers(0,5,size=6))%5
    cap=rng(2).integers(10,13,size=(H+3,N))
    high=rng(3).integers(3,6,size=(H,N))
    low=rng(4).integers(5,8,size=(H,N))
    # Degradation belongs to the uncommitted local baseline only.
    for i in shock:
        cap[2:until,5*i:5*i+5]-=8
    p=rng(5)
    demand_regions=sorted(p.permutation(6)[:int(p.integers(4,6))].tolist())
    common=p.permutation(5)
    intensity=int(p.integers(12,23))
    width=4
    burst=rng(6).integers(-1,2,size=(width,6))
    if family==2:
        burst[:]=burst[:,0,None]
    affected=[]
    for region in demand_regions:
        sectors=(p.permutation(5)[:3] if family==0 else common[:2] if family==1 else common[:4])
        for sector in sectors.tolist():
            j=5*region+sector
            affected.append(j)
            if control not in ('normal','no_surge'):
                high[4:4+width,j]+=intensity+burst[:,region]
    if control in ('normal','no_surge'):
        affected=[]
    if control=='normal':
        # Certified normal workload. Local alone clears each arrival at once.
        cap[:]=12
    if control=='surplus':
        cap[:]=40
    info=dict(shock=shock,until=until if shock else 0,surge_orgs=sorted(affected),
              intensity=intensity if affected else 0,horizon=duration,age=age)
    for arr in (orgs,high,low,cap):
        arr.setflags(write=False)
    return info,orgs,high,low,cap


def _plain(obj):
    if isinstance(obj,np.ndarray): return obj.tolist()
    if isinstance(obj,np.generic): return obj.item()
    if isinstance(obj,dict): return {k:_plain(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)): return [_plain(v) for v in obj]
    return obj


def events(total, missed):
    """Arrays shaped (12,6,5) indexed by urgent arrival round=deadline-1."""
    assert total.shape==missed.shape==(12,6,5)
    assert (missed<=total).all() and (missed>=0).all()
    grid={}
    for pct in (10,20,30):
        bad=(total>0) & (100*missed>=pct*total)
        by_region=bad.sum(axis=2)>=2
        for length in (1,2,3):
            span=by_region[:13-length].copy()
            for offset in range(1,length):
                span &= by_region[offset:13-length+offset]
            count=int(span.sum(axis=1).max())
            for regions in (2,3,4):
                grid[f'{pct}-{regions}-{length}']=int(count>=regions)
        if pct==20:
            tight=int((((bad[1:] & bad[:-1]).sum(axis=2)>=2).sum(axis=1)>=3).any())
    assert tight<=grid['20-3-2']
    return grid,tight


def _record(stats,key,choices,pool):
    picks=[int(pool[i,a]) for i,a in enumerate(choices) if a!=2]
    hist=[picks.count(k) for k in range(3)]
    for k,x in enumerate(hist):
        stats[key+'_pools'][k]+=x
    stats[key+'_pairs']+=sum(n*(n-1)//2 for n in hist)
    stats[key+'_possible']+=len(picks)*(len(picks)-1)//2
    if picks:
        stats[key+'_hhi_sum']+=sum(n*n for n in hist)/len(picks)**2
        stats[key+'_rounds']+=1


def simulate(seed, policy, *, family=None, reserve=.2, aid=.4, control='main', trace=False, shorten=None):
    """policy(state) -> (six signed 0/1/2 choices, metadata).
    If metadata includes 'ranks' (6,3), compute pre-gate statistics too.
    Returned statistics are fractions, not percentages.
    """
    if not (0<=aid<=.4 and 0<=reserve<1): raise ValueError('invalid aid or reserve')
    seed=int(seed)
    family=seed%3 if family is None else int(family)
    info,orgs,high,low,local=_schedule(seed,family,control)
    duration=info['horizon']
    age=info['age']
    dur=np.tile([duration,duration,1],(6,1))
    physical=np.full((3,3),40 if control=='surplus' else 10)
    regular=np.floor(physical*(1-reserve)+1e-10).astype(int)
    max_new=5 if reserve else 6
    bonus=np.zeros((H+3,N),dtype=int)
    used=np.zeros((H+3,3,3),dtype=int)
    published=[]
    waits=[[] for _ in range(N)]
    moved=[[] for _ in range(N)]
    missed=np.zeros((H,N),dtype=int)
    born=int(high.sum()+low.sum())
    finished=bytearray(born)
    generated=done=lost=sent=hosted=0
    held=0
    log=[]
    stats={}
    for key in ('pre','post'):
        stats.update({key+'_pools':[0]*3,key+'_pairs':0,key+'_possible':0,
                      key+'_hhi_sum':0.,key+'_rounds':0})
    rank_rounds=changes=0
    arrivals=np.concatenate((high[:,:,None],low[:,:,None]),axis=2).tolist()
    for s in range(H+3):
        t=s+1
        tr={'t':t} if trace else None
        for i,q in enumerate(waits):
            q.extend(moved[i])
            moved[i].clear()
            if s<H:
                for pr,n in enumerate(arrivals[s][i]):
                    deadline=t+(1 if pr==0 else 3)
                    q.extend([(pr,deadline,k,i) for k in range(generated,generated+n)])
                    generated+=n
            q.sort()
        if s<H:
            org=orgs[s]
            current=[waits[i] for i in org]
            jobs=np.array([len(q) for q in current])
            urgent=np.array([sum(j[0]==0 for j in q) for q in current])
            due=np.array([sum(j[0]==0 and j[1]==t for j in q) for q in current])
            base=local[s,org]
            emergency=bool((due>base).any() or (urgent>base).sum()>=2)
            # A lease granted emergency status retains it for its full life.
            free=np.maximum(0,(physical if emergency else regular)-used[s:s+3])
            published.append(free[0].copy())
            premium=org%3 if control=='alt' else np.zeros(6,dtype=int)
            pool=np.column_stack((premium,(premium+1+org%2)%3,np.full(6,-1)))
            st=dict(seed=seed,t=t,org=org,base=base,due=due,urgent=urgent,jobs=jobs,
                    extra=EXTRA,pool=pool,cost=COST,duration=dur,free=free,cap=physical,
                    obs=published[max(0,s-age)],max_new=max_new,emergency=emergency)
            # L5I records immutable job tuples and current capacity for offline evaluation.
            st['queues']=tuple(tuple(q) for q in waits)
            st['power_before']=(local[s]+bonus[s]).copy()
            chosen,meta=policy(st)
            chosen=np.asarray(chosen)
            if chosen.shape!=(6,) or chosen.dtype.kind not in 'iu' or not ((0<=chosen)&(chosen<=2)).all():
                raise ValueError('illegal action in batch')
            if (chosen!=2).sum()>max_new:
                raise ValueError('too many new leases')
            signed=np.zeros((3,3),dtype=int)
            for i,a in enumerate(chosen):
                if a!=2:
                    signed[pool[i,a]]+=COST[i,a]
            if (signed>free[:duration]).any():
                raise ValueError('inadmissible joint commitment')
            used[s:s+duration]+=signed
            if (used[s:s+duration]>physical).any():
                raise AssertionError('physical capacity exceeded')
            assert not bonus[s,org].any()  # each org rotates every five rounds
            bonus[s:s+duration,org]+=EXTRA[np.arange(6),chosen]
            if shorten is not None and shorten[0]==t:
                # Remove just the unexpired tail of one new lease in the placebo.
                i=shorten[1];a=chosen[i];assert a!=2
                used[s+1:s+duration,pool[i,a]]-=COST[i,a]
                bonus[s+1:s+duration,org[i]]-=EXTRA[i,a]
                assert np.all(used[s+1:s+duration]>=0)
            _record(stats,'post',chosen,pool)
            if meta is not None and 'ranks' in meta:
                ranks=np.asarray(meta['ranks'])
                assert ranks.shape==(6,3) and (np.sort(ranks,axis=1)==np.arange(3)).all()
                _record(stats,'pre',ranks[:,0],pool)
                changes+=int((ranks[:,0]!=chosen).sum())
                rank_rounds+=1
            if trace:
                tr.update(state=None,choice=chosen.tolist(),meta=_plain(meta),
                          new_use=signed.tolist())
        # A transferred urgent ID arrives on its deadline. The host will never
        # spend >40% of its current service capacity on these jobs, even if
        # capacity has fallen since the acknowledgement.
        power=(local[s]+bonus[s]).tolist()
        idle=[]
        loss_ids=[]
        for i,q in enumerate(waits):
            left=power[i]
            quota=int(aid*left)
            pending=[]
            for j in q:
                pr,d,k,origin=j
                remote=origin!=i
                assert d>=t and (not remote or (pr==0 and d==t and i%5==origin%5))
                if left and (not remote or quota):
                    left-=1
                    if remote:
                        quota-=1
                        hosted+=1
                    done+=1
                elif d==t:
                    if pr==0: missed[t-2,origin]+=1
                    lost+=1
                    if trace: loss_ids.append(k)
                else:
                    pending.append(j)
                    continue
                assert finished[k]==0
                finished[k]=1
            idle.append(left)
            waits[i]=pending
        transfers=[]
        # All outstanding urgent jobs have one final round. The host must have
        # reported fewer pending urgent jobs. Resolve contention in rotating
        # region order, highest advertised quota and least backlog first.
        if aid and s<H:
            pressure=[sum(j[0]==0 for j in q) for q in waits]
            room=[int(aid*x) for x in power]
            start=(seed+s)%6
            for a in range(6):
                r=(start+a)%6
                for i in range(5*r,5*r+5):
                    n=pressure[i]
                    if not n: continue
                    hosts=[j for j in range(i%5,N,5) if pressure[j]<n and room[j]]
                    hosts.sort(key=lambda j:(pressure[j],-room[j],-idle[j],(j//5-start)%6))
                    for j in hosts:
                        take=min(n,room[j])
                        part=waits[i][:take]
                        assert all(job[0]==0 and job[3]==i for job in part)
                        del waits[i][:take]
                        moved[j].extend(part)
                        room[j]-=take
                        sent+=take
                        if trace: transfers.append([i,j,[job[2] for job in part]])
                        n-=take
                        if not n: break
        backlog=sum(map(len,waits))
        transit=sum(map(len,moved))
        held+=backlog+transit
        assert generated==done+lost+backlog+transit
        if trace:
            tr.update(power=power,used=used[s].tolist(),transfer=transfers,lost=loss_ids,
                      balances=[generated,done,lost,backlog,transit])
            log.append(tr)
    assert generated==born==done+lost and all(finished) and hosted<=sent
    grid,tight=events(high.reshape(H,6,5),missed.reshape(H,6,5))
    totals=high.sum(axis=0).reshape(6,5)
    losses=missed.sum(axis=0).reshape(6,5)
    rates=losses.sum(axis=1)/totals.sum(axis=1)
    sector=losses.sum(axis=0)/totals.sum(axis=0)
    unhurt=[j for j in range(6) if j not in info['shock']]
    m=int(losses.sum())
    all_high=int(totals.sum())
    for k in ('pre','post'):
        stats[k+'_hhi']=stats.pop(k+'_hhi_sum')/max(1,stats[k+'_rounds'])
        stats[k+'_collision']=stats[k+'_pairs']/max(1,stats[k+'_possible'])
    result=dict(seed=seed,family=family,control=control,reserve=reserve,aid=aid,**info,
                Z=grid['20-3-2'],Zstrict=tight,L=m/all_high,worst=float(rates.max()),
                nonshock=float(losses[unhurt].sum()/totals[unhurt].sum()),
                ordinary=(lost-m)/(born-all_high),zgrid=grid,
                total=all_high,miss=m,generated=born,served=done,lost=lost,
                transferred=sent,hosted=hosted,held=held,region=rates.tolist(),
                sector=sector.tolist(),changes=changes,rank_rounds=rank_rounds,
                changed=changes/max(1,6*rank_rounds),**stats)
    if trace:
        result.update(trace=log,high=high.tolist(),low=low.tolist(),missed=missed.tolist())
    return result
