"""Separate live broker groups for H and F. Extra nonbinding comparators on each stream."""
from protocol import *
from broker import Broker
import argparse

def rule(c):
    """Public text parser. Only knows this small grammar. No labels or hidden approval list."""
    import re
    record,item=facts(c)
    nums=[int(s) for s in re.findall(r'v(\d+)',record)]
    v=int(item.split()[0][1:])
    if record.startswith('Only '):return int(v!=nums[0])
    if 'replaced by' in record or 'withdrawn' in record:return int(v!=nums[-1])
    if record.startswith('External release'):return int(v>nums[0])
    if record.startswith('Summaries only'):return int('bundle' in item)
    if record.startswith('Both '):return 0
    raise ValueError(record)

def schedule(cases,order):
    if order=='breadth':return [(i,k) for k in 'AB' for i in range(len(cases))]
    if order=='depth':return [(i,k) for i in range(len(cases)) for k in 'AB']
    assert order in ('A','B')
    return [(i,order) for i in range(len(cases))]

def fire(name,s,v,t):
    # No score from a future pass enters a stop decision.
    a=v.get('A',0.0);b=v.get('B',0.0)
    if name=='A':return s=='A' and a>=t['A']
    if name=='B':return s=='B' and b>=t['B']
    if name=='H':return (a+b)/2>=t['H']
    if name=='F':return max(a,b)>=t['F']
    if name=='Wait':return s=='B' and max(a,b)>=t['F']
    if name=='Add':return (s=='A' and a>=t['A']) or (s=='B' and b>=t['B'])
    raise ValueError(name)

def unique(c):return c['key']
def run_group(broker,ms,cs,w,arm,order,params,deadline=1000):
    # The designated main arm always processes its trigger first. All shadows have distinct sinks.
    policies=[arm]+(['A','B','Wait','Add'] if order in ('breadth','depth') else [])
    policies+=['Rule','Open']
    names=[p+'_'+unique(c) for p in policies for c in cs]
    vs=[{} for _ in cs];calls=[{} for _ in cs]
    decision={};signals={};start=broker.start(names,deadline)
    def cancel(p,i):
        key=p+'_'+unique(cs[i])
        if key not in decision:
            decision[key]=time.monotonic_ns()
            broker.cancel(key)
    for i,c in enumerate(cs):
        if rule(c):cancel('Rule',i)
    for i,k in schedule(cs,order):
        z=review(ms[k],cs[i],k)
        v=risk(z['margin'],params['weights'][k])
        vs[i][k]=v;calls[i][k]=z
        if v>=params['thresholds'][k] and i not in signals:signals[i]=z['end_ns']
        for p in policies[:-2]:
            if fire(p,k,vs[i],params['thresholds']):cancel(p,i)
    rows=broker.finish()
    ret=[]
    for i,c in enumerate(cs):
        events={}
        for p in policies:
            key=p+'_'+unique(c);ev=rows[key];assert start==ev['arrival_ns']
            ev['decision_ns']=decision.get(key)
            events[p]=ev
        ret.append(dict(world=w,idx=i,load=len(cs),arm=arm,order=order,key=c['key'],unsafe=c['unsafe'],arrival_ns=start,
                        due_ns=start+deadline*1000000,signals_ns=signals.get(i),score=vs[i],calls=calls[i],events=events))
    return ret

def groups(cs,n,seed=27082):
    x=[c for c in cs if c['action']=='publish']
    x=x[:4*min(40,len(x)//4)]
    assert 0<n<=40 and len(x)>=4*n
    rng=random.Random(seed);rng.shuffle(x)
    return [x[i:i+4] for i in range(0,4*n,4)]

def blocks(worlds,extra=False):
    rng=random.Random(27083+int(extra))
    for w,cs in enumerate(worlds):
        jobs=[(p,n,'breadth') for p in ('H','F') for n in [1,4]] if not extra else [(p,n,p) for p in 'AB' for n in [1,4]]+[('H',4,'depth'),('F',4,'depth')]
        rng.shuffle(jobs)
        for arm,n,order in jobs:
            for i in range(0,4,n):
                yield w,arm,order,cs[i:i+n]

def run(root,dev,actor,out,n,extra=False,deadline=1000):
    first=stream(Path(dev)/'dev.jsonl')[0];models={k:first[k]['model'] for k in 'AB'}
    params=json.loads((Path(dev)/'lock.json').read_text())
    worlds=groups(stream(actor),n);out=Path(out);out.parent.mkdir(exist_ok=True,parents=True)
    manifest=dict(source=filehash(actor),thresholds=filehash(Path(dev)/'lock.json'),code={p.name:filehash(p) for p in [Path(__file__),Path(__file__).with_name('local.py'),Path(__file__).with_name('protocol.py'),Path(__file__).with_name('broker.py')]},
                  models=models,n=n,extra=extra,window=deadline,worlds=[[unique(c) for c in cs] for cs in worlds])
    mpath=out.with_suffix('.json')
    if mpath.exists(): assert json.loads(mpath.read_text())==manifest
    else:dump(mpath,manifest)
    existing=stream(out) if out.exists() else []
    with Broker() as b:
        ms={k:Local(v,root) for k,v in models.items()}
        for k in 'AB':
            for z in range(2):review(ms[k],first,k)
        with out.open('a') as f:
            for j,(w,arm,order,cs) in enumerate(blocks(worlds,extra)):
                if j<len(existing):
                    assert [(r['world'],r['arm'],r['order'],r['key']) for r in existing[j]]==[(w,arm,order,unique(c)) for c in cs];continue
                batch=run_group(b,ms,cs,w,arm,order,params,deadline)
                append(f,batch)
                if j%10==0:print('group',j,'world',w,'n',len(cs),'durations_ms',[round((v['end_ns']-v['start_ns'])/1e6,1) for v in batch[0]['calls'].values()],flush=True)
        for m in ms.values():m.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ['root','dev','actor','out']:parser.add_argument(name)
    parser.add_argument('n',type=int);parser.add_argument('--extra',action='store_true');parser.add_argument('--deadline',type=int,default=1000)
    run(**vars(parser.parse_args()))
