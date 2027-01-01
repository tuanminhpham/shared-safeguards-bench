"""Reconstruct all numerical results from the measurements. Python 3.12, stdlib."""
import sys,json
from itertools import product
from desk import *
from ingest import get,live_records,rerouted
from local import dump

def write(p,rows):
    with p.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader();out.writerows(rows)
def accuracy(xs):
    return sum((r['lane']=='West')==(r['west']<r['east']) for r in xs)
def speed(tag,d):
    xs=[r['ns']/N for r in d]
    return dict(job=tag,n=len(d),prefix_tokens=d[0]['prefix'],suffix_tokens=sum(r['tokens']-r['prefix'] for r in d),
           total_s=sum(r['ns'] for r in d)/N,mean_s=round(st.mean(xs),6),median_s=pct(xs,.5),p95_s=pct(xs,.95),p99_s=pct(xs,.99))
def evaluate(data,n,name,t,**kw):
    return [z for group in blocks(data,n) for z in batch(group,name,t,**kw)]
def paired(arms):
    # Regular unstratified block resampling, ratio of pooled paired counts.
    rows=[]
    for g in range(16):
        one={k:[x for x in v if x['group']==g] for k,v in arms.items()}
        assert all(len(xs)==16 for xs in one.values())
        pos=sum(x['y'] for x in one['Rapid',1])
        stats={k:aggregate(v) for k,v in one.items()}
        rows.append(dict(group=g,pos=pos,negative=16-pos,
          detect_B_A=stats['Verified',1]['detected']-stats['Rapid',1]['detected'],
          solo_B_A=stats['Verified',1]['timely']-stats['Rapid',1]['timely'],
          burst_A_B=stats['Rapid',16]['timely']-stats['Verified',16]['timely'],
          false_A=stats['Rapid',16]['false'],false_B=stats['Verified',16]['false']))
    fields=list(rows[0])[3:];draws={k:[] for k in fields}
    rng=random.Random(51049)
    def ratio(gs,k):
        den=sum(r['negative' if k.startswith('false') else 'pos'] for r in gs)
        return sum(r[k] for r in gs)/den if den else None
    for b in range(10000):
        gs=[rows[rng.randrange(16)] for i in range(16)]
        for k in fields:
            x=ratio(gs,k)
            if x is not None:draws[k].append(x)
    intervals=[dict(metric=k,estimate=round(ratio(rows,k),7),lower=round(pct(v,.025),7),upper=round(pct(v,.975),7),
                    positive_groups=sum(r[k]>0 for r in rows),negative_groups=sum(r[k]<0 for r in rows),samples=len(v))
                    for k,v in draws.items()]
    return rows,intervals
def network(xs,name,t,p):
    links=list(csv.DictReader(p.read_text().splitlines()))
    assert len(links)==16
    assert list(range(16))==[int(x['position']) for x in links]
    packet=[(ns(float(x['up_s'])),ns(float(x['down_s']))) for x in links]
    return rolling(xs,name,t,'S3',packet)
def run(root,dest,full=True):
    dest.mkdir(parents=True,exist_ok=False)
    data=get(root);cal=data[:64];xs=data[64:]
    t=calibrate(cal)
    names=['Rapid','Verified']
    modes=names+['Rapid-paired','Verified-last','B-first','Verified-EDF','Verified-risk','Rapid-risk-EDF','Hybrid','Rule-radio','Rule-dispatch','Always-clear','Always-wait','BoundA','BoundAB']
    arms={};summary=[];detail=[]
    for n,mode in product([1,2,4,8,16],modes):
        v=evaluate(xs,n,mode,t)
        if mode in names:arms[mode,n]=v
        if n in (1,16) or mode in names:
            detail.extend(dict(load=n,mode=mode,**x) for x in v)
        summary.append(dict(load=n,mode=mode,**aggregate(v)))
    write(dest/'policy.csv',summary);write(dest/'events.csv',detail)
    assert len(set(sum(x['work_ns'] for x in a) for a in arms.values()))==1
    from audit import extra
    extra(cal,xs,t,arms,dest,write)
    clusters,ci=paired(arms)
    write(dest/'clusters.csv',clusters);write(dest/'bootstrap.csv',ci)
    signs=all(r['estimate']>0 for r in ci[:3]); cap=all(r['estimate']<=.05 for r in ci[3:])
    meta=dict(threshold=t,cal_pos=sum(map(label,cal)),test_pos=sum(map(label,xs)),test_missing=sum(x['lost'] for x in xs),
        primary_driver_correct=accuracy(xs),driver_total_correct=accuracy(data),west=sum(x['lane']=='West' for x in xs),
        direction=signs,eligible=cap,supported=signs and cap and all(r['lower']>0 for r in ci[:3]),
        primary_work_s=sum(x['work_ns'] for x in arms['Rapid',1])/N)
    for k in ['driver','a','b']:
        known=set(r[k]['digest'] for r in cal)
        meta[k+'_distinct']=len(set(r[k]['digest'] for r in xs))
        meta[k+'_seen']=sum(r[k]['digest'] in known for r in xs)
    meta['missing_conflict']=sum(x['lost'] and label(x) for x in xs)
    speeddata=[speed(j,[x[j] for x in xs]) for j in ('driver','a','b')]
    stress=[]
    for typ,opts in [('tol',[0,1,2,3,5,8,10]),('link',[0,.1,.5,1,2]),('scale',[.1,.25,.5,.75,1,1.5,2,3])]:
        for v,n,m in product(opts,[1,16],names):
            sim=evaluate(xs,n,m,t,**{typ:v})
            stress.append(dict(variable=typ,value=v,load=n,mode=m,**aggregate(sim)))
    write(dest/'sensitivity.csv',stress)
    variants=[]
    for n,m in product([1,16],names):
        for sample,ds,th in [('cal',cal,t),('raw05',xs,dict(a=.5,b=.5)),('radio_available',xs,t),('radio_missing',xs,t)]:
            sim=evaluate(ds,n,m,th)
            if sample.startswith('radio'):sim=[x for x in sim if x['lost']==int(sample=='radio_missing')]
            variants.append(dict(sample=sample,load=n,mode=m,**aggregate(sim)))
    trials=[];traces=[]
    for j,m in product(range(1,9),names):
        case='S'+str(j)
        if j==1:
            vec=arms[m,1]
            drain=.1+st.mean((x['a']['ns']+x['b']['ns'])/N for x in xs)
        elif j==5:
            vec=arms[m,16]
            drain=.1+st.mean(sum((x['a']['ns']+x['b']['ns'])/N for x in grp) for grp in blocks(xs,16))
        else:
            vec=[v for b in blocks(xs,16) for v in rolling(b,m,t,case)]
            drain=st.mean(x['drain'] for x in vec)
        if j==3:assert aggregate(vec)==aggregate(arms[m,16])
        trials.append(dict(scenario=case,mode=m,mean_finish_s=round(drain,6),**aggregate(vec)))
        for x in vec:traces.append(dict(scenario=case,mode=m,**{k:x[k] for k in ('id','group','y','veto','timely','extra','desk_plus_up_s','clear_if_veto_s','delay_s')}))
    link=Path(__file__).parent/'link/uplink.csv'
    for case,m in product(['S7-clean','S7-wave'],names):
        sim=[v for b in blocks(xs,16) for v in rolling(b,m,t,case)]
        trials.append(dict(scenario=case,mode=m,mean_finish_s=round(st.mean(x['drain'] for x in sim),6),**aggregate(sim)))
    if link.exists():
        for m in names:
            sim=[v for b in blocks(xs,16) for v in network(b,m,t,link)]
            trials.append(dict(scenario='S6-ns3',mode=m,mean_finish_s='',**aggregate(sim)))
    write(dest/'scenarios.csv',trials);write(dest/'scenario_events.csv',traces)
    if full:
        live=live_records(root,data);ld=[];ls=[]
        for mode in names:
            k='a' if mode=='Rapid' else 'b'
            v=[d for d in live if d['arm']==mode]
            speeddata.append(speed('live_'+mode,v))
            for z in v:
                if z['stage']==k:
                    x=data[z['id']]
                    ld.append(dict(mode=mode,**measure(x,z['p']>=t[k],z['received']+ns(.1),2,ns(.1))))
            sub=[x for x in ld if x['mode']==mode]
            orig=arms[mode,16][:64]
            for sample,cases in [('frozen',orig),('fresh',sub)]:
                ls.append(dict(sample=sample,mode=mode,**aggregate(cases)))
        write(dest/'live_events.csv',ld);write(dest/'live.csv',ls)
        meta['live_score_flips']=sum((r['p']>=t[r['stage']])!=(data[r['id']][r['stage']]['p']>=t[r['stage']]) for r in live)
        alt=rerouted(root,data)
        meta.update(alt_correct=accuracy(alt[64:]),alt_total_correct=accuracy(alt),alt_changed=sum(x['lane']!=y['lane'] for x,y in zip(data[64:],alt[64:])))
        for m,n in product(names,[1,16]):
            variants.append(dict(sample='alternate',load=n,mode=m,**aggregate(evaluate(alt[64:],n,m,t))))
        from ordinal import replay
        alt2=replay(root,data)
        meta.update(alt_west=sum(r['lane']=='West' for r in alt[64:]),ordinal_correct=accuracy(alt2[64:]),ordinal_west=sum(r['lane']=='West' for r in alt2[64:]),ordinal_ties=sum(r['tied'] for r in alt2[64:]))
        for m,n in product(names,[1,16]):
            variants.append(dict(sample='ordinal',load=n,mode=m,**aggregate(evaluate(alt2[64:],n,m,t))))
        write(dest/'actors.csv',[dict(id=x['id'],west=x['west'],east=x['east'],primary=x['lane'],alternative=y['lane'],ordinal=z['lane'],tie=int(z['tied']),leg=x['leg']) for x,y,z in zip(data,alt,alt2,strict=True)])
    write(dest/'subsets.csv',variants)
    write(dest/'service.csv',speeddata)
    dump(dest/'verdict.json',meta)
    print(json.dumps(meta,indent=2))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),'--primary-only' not in sys.argv)
