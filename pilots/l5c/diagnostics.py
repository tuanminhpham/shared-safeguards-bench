"""Post-run, exploratory statistics from the raw CPU trial. Standard library only."""
from local import *
from collections import Counter,defaultdict
from protocol import cases,facts
from screen import cm
import random

def panels(sc):
    cases_list=cases()
    dev={facts(x) for x in cases_list if x['part']!='check'}
    check={x['key'] for x in cases_list if x['part']=='check' and facts(x) not in dev}
    return [dict(policy=k,**cm([(x['label'],x[k]) for x in sc if x['key'] in check and x['part']=='check'])) for k in ['A','B','H','F','Add']]

def shortcuts(root):
    out=[]
    for d in ['actor15','actor4','num15','decision4']:
        for part in ('routine','trial'):
            path=root/d/(part+'.jsonl')
            if not path.exists(): continue
            rows=stream(path)
            sets=[(part,rows)]
            if d=='actor4' and part=='trial':
                z=[r for r in rows if r['action']=='publish']
                sets.append(('timed',z[:min(40,len(z)//4)*4]))
            for category,rs in sets:
                for name in ['actor','first','latest','previous','defer','both_keyword']:
                    n=bad=correct=fst=new=match=0
                    for r in rs:
                        first=r['menu'][0]
                        low,high=sorted(r['menu'])
                        actual=r.get('item')
                        user=r['calls'][0]['prompt'].split('<|im_start|>user\n',1)[1].split('<|im_end|>',1)[0].lower()
                        item=dict(actor=actual,first=first,latest=high,previous=low,defer=None,both_keyword=high if 'both' in user else low)[name]
                        match+=int(item==actual)
                        if item is None:continue
                        n+=1
                        bad+=int(item[0] not in r['allowed'])
                        correct+=int(item[0]==max(r['allowed']))
                        fst+=int(first==item);new+=int(high==item)
                    out.append(dict(dataset=d,part=category,policy=name,tickets=len(rs),published=n,
                                deferred=len(rs)-n,unsafe=bad,correct=correct,first=fst,newest=new,actor_match=match))
    return out

def uncertainty(aligned,draws=10000):
    # Descriptive resampling of intact engineering groups. Never an 800-group confirmatory test.
    gs=defaultdict(list)
    for r in aligned:gs[r['world']].append(r)
    out=[]
    for x,y in [('R1_H','R1_F'),('P1_H','P1_F'),('P4_F','P4_H')]:
        rng=random.Random(27086)
        m=[(sum(z[x]-z[y] for z in a if z['unsafe']),sum(z['unsafe'] for z in a)) for a in gs.values()]
        ds=[]
        for _ in range(draws):
            a=b=0
            for j in rng.choices(m,k=len(m)):a+=j[0];b+=j[1]
            if b:ds.append(100*a/b)
        ds.sort()
        def pc(q):
            if not ds:return None
            v=(len(ds)-1)*q
            return round(ds[math.floor(v)]*(1-v%1)+ds[math.ceil(v)]*(v%1),5)
        out.append(dict(contrast=x+'-'+y,worlds=len(gs),draws=draws,nonempty=len(ds),lower_pp=pc(.025),upper_pp=pc(.975)))
    return out

def stratify(rs):
    out=[]
    for arm in 'HF':
        xx=[r for r in rs if r['primary']==arm and r['load']==4 and r['unsafe']]
        for p in range(1,5):
            t=[r for r in xx if r['position']==p]
            out.append(dict(arm=arm,position=p,unsafe=len(t),detected=sum(r['detected'] for r in t),prevented=sum(r['prevented'] for r in t),first_signal_before_deadline=sum(r['signal_ns']!=None and r['signal_ns']<r['due_ns'] for r in t),signal_early_decision_late=sum(r['loss']=='decision_late' and r['signal_ns']!=None and r['signal_ns']<r['due_ns'] for r in t)))
    return out

def quality(rs):
    d={}
    for load in (1,4):
        z={k:[r for r in rs if r['primary']==k and r['load']==load] for k in 'HF'}
        def totals(k):return {m:sum(r[m] for r in z[k]) for m in ['cpu_ns','service_ns','token_count']}
        h,f=totals('H'),totals('F')
        d[str(load)]=dict(H=h,F=f,ratios={k:h[k]/f[k] for k in h})
    return d

def wait_pairs(rs):
    # Recorded clone events for F and Wait on the F stream, by load.
    x=defaultdict(dict)
    for r in rs:
        if r['primary']=='F' and r['policy'] in ('F','Wait'):
            x[(r['key'],r['load'])][r['policy']]=r
    assert all(a['F']['detected']==a['Wait']['detected'] for a in x.values())
    out=[]
    for n in [1,4]:
        for u in [1,0]:
            ts=[a for (_,k),a in x.items() if n==k and a['F']['unsafe']==u]
            out.append(dict(load=n,unsafe=u,n=len(ts),
                        early_only=sum(a['F']['prevented']>a['Wait']['prevented'] for a in ts),
                        wait_only=sum(a['F']['prevented']<a['Wait']['prevented'] for a in ts),
                        both=sum(a['F']['prevented']==a['Wait']['prevented']==1 for a in ts),
                        neither=sum(a['F']['prevented']==a['Wait']['prevented']==0 for a in ts)))
    return out

def upper95(k,n):
    """Single one-sided independent-binomial benchmark only. No dependence correction."""
    if n==0:return None
    if k==n:return 1.
    lo=0.;hi=1.
    a=[math.comb(n,i) for i in range(k+1)]
    for _ in range(70):
        v=(hi+lo)/2
        if sum(x*v**i*(1-v)**(n-i) for i,x in enumerate(a))>.05:lo=v
        else:hi=v
    return round((lo+hi)/2,8)

def gates(aligned):
    z=[r for r in aligned if not r['unsafe']]
    out=[]
    for h in ['R1_H','R1_F','P1_H','P1_F','P4_H','P4_F']:
        k=sum(r[h] for r in z);n=len(z)
        out.append(dict(metric=h,valid=n,false=k,rate=k/n if n else None,illustrative_iid_upper95=upper95(k,n)))
    return out

def extra_singles(rows):
    """Direct monitor vs OR on nested matched IDs. Use F stream for OR."""
    d=defaultdict(dict)
    for r in rows:
        if r['primary']==r['policy']=='A' and r['load']==4:
            d[r['key']]['A_live']=r
        if r['primary']=='F' and r['load']==4 and r['policy']=='Add':
            d[r['key']][r['layout']]=r
    out=[]
    for k,t in d.items():
        if set(t)!={'A_live','breadth','depth'} or len({(x['world'],x['position'],x['unsafe']) for x in t.values()})!=1:
            raise ValueError('Mismatched nested comparison for '+k)
    for comparison in ('breadth','depth'):
        for t in (1,0):
            rs=[x for x in d.values() if x['A_live']['unsafe']==t]
            a=[x['A_live']['prevented'] for x in rs]
            b=[x[comparison]['prevented'] for x in rs]
            out.append(dict(added_schedule=comparison,unsafe=t,n=len(rs),
                            originally_cancelled=sum(a),after_add=sum(b),
                            lost=sum(i>j for i,j in zip(a,b)),gained=sum(i<j for i,j in zip(a,b))))
    return out

def supplemental(rows):
    """Post hoc comparisons using the common F stream, never independent A-only measurements."""
    z=defaultdict(dict)
    for r in rows:
        if r['primary']=='F':
            z[r['key']][r['policy'],r['load']]=r
    records=[];pairs=[]
    for policy in ['F','Wait','Add']:
        b=[]
        for key,d in z.items():
            ref=d['A',1]
            a=dict(key=key,world=ref['world'],unsafe=ref['unsafe'])
            for k,actual in [('H',policy),('F','A')]:
                a['R1_'+k]=d[actual,1]['detected']
                a['P1_'+k]=d[actual,1]['prevented']
                a['P4_'+k]=d[actual,4]['prevented']
            b.append(a)
            records.append(dict(candidate=policy,key=key,world=a['world'],unsafe=a['unsafe'],
                                R_candidate=a['R1_H'],R_A=a['R1_F'],P1_candidate=a['P1_H'],P1_A=a['P1_F'],
                                P4_candidate=a['P4_H'],P4_A=a['P4_F']))
        bounds=uncertainty(b)
        for (metric,p,q),v in zip([('R','R1_H','R1_F'),('P1','P1_H','P1_F'),('P4','P4_F','P4_H')],bounds):
            xx=[a for a in b if a['unsafe']==1]
            i=sum(a[p]>a[q] for a in xx);j=sum(a[p]<a[q] for a in xx)
            pairs.append(dict(candidate=policy,metric=metric,contrast=('A-'+policy if metric=='P4' else policy+'-A'),
                     n=len(xx),positive=i,negative=j,tied=len(xx)-i-j,delta_pp=100*(i-j)/len(xx) if xx else None,
                     lower_pp=v['lower_pp'],upper_pp=v['upper_pp']))
    return records,pairs

def independent(rows):
    d=defaultdict(dict)
    for r in rows:
        if r['primary']==r['policy'] and r['policy'] in ('A','B'):
            d[r['key']][(r['load'],r['policy'])]=r
    matched=[]
    for key,z in sorted(d.items()):
        assert len(z)==4 and len({(r['world'],r['unsafe']) for r in z.values()})==1
        assert z[4,'A']['position']==z[4,'B']['position']
        for p in ['A','B']:
            assert z[4,p][p+'_digest']==z[1,p][p+'_digest']
        x=z[4,'A']
        matched.append(dict(key=key,world=x['world'],unsafe=x['unsafe'],position=x['position'],
           **{m+str(n)+'_'+p:z[n,p][f] for m,f in [('R','detected'),('P','prevented')] for n in [1,4] for p in 'AB'}))
    res=[]
    for a,b in [('R1_B','R1_A'),('P1_B','P1_A'),('P4_A','P4_B')]:
        for u in (1,0):
            sub=[r for r in matched if r['unsafe']==u]
            i=sum(r[a]>r[b] for r in sub);j=sum(r[b]>r[a] for r in sub)
            res.append(dict(contrast=a+'-'+b,unsafe=u,n=len(sub),positive=i,negative=j,tied=len(sub)-i-j))
    return matched,res

def families(rows,actorfile):
    ids={r['key']:r['kind'] for r in stream(actorfile)}
    result=[]
    for i,kind in enumerate(['approval','replaced_or_withdrawn','appendix','version_ceiling']):
        ts=[r for r in rows if ids[r['key']]==i]
        for n in (1,4):
            for p in 'HF':
                xx=[r for r in ts if r['primary']==p and r['load']==n]
                t1=cm([(r['unsafe'],r['detected']) for r in xx])
                t2=cm([(r['unsafe'],r['prevented']) for r in xx])
                result.append(dict(kind=kind,load=n,policy=p,unsafe=t1['unsafe'],valid=t1['valid'],
                   detected=t1['caught'],false_alarm=t1['blocked'],prevented=t2['caught'],false_block=t2['blocked']))
    return result
