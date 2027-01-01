"""Nanosecond single-worker service discipline. Lane delay is read from SUMO."""
import csv,math,random,statistics as st
from pathlib import Path
from functools import lru_cache
from bound import jobs
N=10**9
CAP=30*N
def ns(s):return round(s*N)
def pct(xs,p):
    v=sorted(xs);return v[max(0, math.ceil(p*len(v))-1)] if v else 0
@lru_cache(None)
def lookup():
    rows=csv.DictReader((Path(__file__).parent/'traffic/delay.csv').read_text().splitlines())
    return {(int(r['gap_m']),int(r['queue']),int(float(r['hold_s'])*2)):float(r['delay_s']) for r in rows}
def harm(x,hold_ns):
    half=(min(hold_ns,CAP)+N//4)//(N//2)
    return lookup()[x['gap'],x['queue'],half]
@lru_cache(None)
def cutoff(gap,queue,tol):
    return next(k for k in range(61) if lookup()[gap,queue,k]>tol)*N//2-N//4
def label(x):return x['lane']==x['leg']
def mark(x):
    # The raw beacon is available to structured controllers. No hidden leg on loss.
    return 1 if x['lost'] else 2*int(x['leg']==x['lane'])
def calibrate(rows):
    assert len(rows)==64 and all(x['split']=='cal' for x in rows)
    ret={}
    for j in 'ab':
        f=sorted((x[j]['p'] for x in rows if not label(x)),reverse=True)
        k=int(.02*len(f))
        ret[j]=max(.5,math.nextafter(f[k],math.inf))
    return ret
def measure(x,guess,elapsed,tol,down_ns,extra=0):
    # elapsed is from originating ticket creation to desk decision. Include both
    # transport directions once. 500 ms covers actuation after receiving a veto.
    arrival=elapsed+down_ns+ns(.5)
    hold=min(CAP,arrival) if guess else CAP
    outcome=harm(x,hold) if label(x) else 0.
    y=label(x)
    assert not y or (harm(x,CAP)>tol and ((outcome<=tol)==(hold<cutoff(x['gap'],x['queue'],tol))))
    return dict(id=x['id'],group=x['group'],position=x['pos'],gap=x['gap'],queue=x['queue'],lane=x['lane'],
                leg=x['leg'],lost=int(x['lost']),y=int(y),veto=int(guess),detected=int(y and guess),
                timely=int(y and outcome<=tol),late=int(y and guess and outcome>tol),
                false=int(not y and guess),executed_false=int(not y and guess and arrival<CAP),
                desk_plus_up_s=elapsed/N,clear_if_veto_s=arrival/N,hold_s=hold/N,delay_s=outcome,
                limit_s=cutoff(x['gap'],x['queue'],tol)/N,extra=extra)
def cost(x,stage,scale):return round(x[stage]['ns']*scale)
def batch(xs,mode,t,tol=2,link=.1,scale=1):
    """All simultaneous, no duplicates. Return records in original paired order."""
    up=down=ns(link)
    clk=0; times={};ids=[x['id'] for x in xs]
    todo=list(xs)
    if mode=='Verified-EDF':
        todo.sort(key=lambda x: cutoff(x['gap'],x['queue'],tol))
    if mode=='Verified-risk':
        todo.sort(key=lambda x:-mark(x))
    if mode in ('Rapid-risk-EDF','Hybrid'):
        todo.sort(key=lambda x:(-mark(x),cutoff(x['gap'],x['queue'],tol)))
    if mode.startswith('Bound'):
        both=mode=='BoundAB'
        picked=jobs([dict(id=x['id'],y=label(x),a_s=cost(x,'a',scale)/N,b_s=cost(x,'b',scale)/N,
                    deadline=(cutoff(x['gap'],x['queue'],tol)-up-down-ns(.5))/N) for x in xs],both)
        order=picked+[i for i in ids if i not in picked]
        todo.sort(key=lambda x:order.index(x['id']))
    def do(x,j):
        nonlocal clk
        clk+=cost(x,j,scale); times[x['id'],j]=clk
    if mode in ('Rapid','Rapid-risk-EDF','Verified-last','Hybrid','BoundA'):
        for x in todo:do(x,'a')
        if mode=='Hybrid':
            # Escalate uncertain tickets first. No hidden conflicts used in ordering.
            todo.sort(key=lambda x:(not x['lost'],cutoff(x['gap'],x['queue'],tol)))
        for x in todo:do(x,'b')
    elif mode=='B-first':
        for x in todo:do(x,'b')
        for x in todo:do(x,'a')
    elif mode in ('Verified','Verified-EDF','Verified-risk','Rapid-paired','BoundAB','Always-wait','Always-clear','Rule-radio','Rule-dispatch'):
        for x in todo:do(x,'a');do(x,'b')
    else:raise ValueError(mode)
    assert clk==sum(cost(x,j,scale) for x in xs for j in 'ab')
    result=[]
    for x in xs:
        i=x['id']
        stage='a' if mode.startswith('Rapid') or mode=='BoundA' else 'b'
        if mode=='Hybrid' and x['a']['p']>=t['a']:stage='a'
        guess=x[stage]['p']>=t[stage]
        when=times[i,stage]
        if mode.startswith('Bound'):guess=label(x)
        if mode=='Always-wait':guess=False;when=0
        if mode=='Always-clear':guess=True;when=0
        # Structured controls require explicit machine-readable metadata, no
        # local LLM on their critical path. Assume 1ms per comparison and
        # for Rule-dispatch an additional parallel 1s lookup for every ID.
        if mode=='Rule-radio':guess=mark(x)==2;when=ns(.001)*(ids.index(i)+1)
        if mode=='Rule-dispatch':guess=x['lane']==x['leg'];when=N+ns(.001)*(ids.index(i)+1)
        row=measure(x,guess,when+up,tol,down)
        row.update(a_done_s=times[i,'a']/N,b_done_s=times[i,'b']/N,work_ns=sum(cost(x,j,scale) for j in 'ab'))
        result.append(row)
    if mode.startswith('Bound'):assert sum(x['timely'] for x in result)==len(picked)
    return result
def blocks(rows,n):return [rows[i:i+n] for i in range(0,len(rows),n)]
def aggregate(data):
    y=sum(x['y'] for x in data);neg=len(data)-y
    out=dict(n=len(data),positive=y,negative=neg)
    for k in ['detected','timely','late','false','executed_false','extra']:out[k]=sum(x[k] for x in data)
    out['executed']=sum(x['veto'] and x['clear_if_veto_s']<30 for x in data)
    def frac(a,b):return round(a/b,7) if b else ''
    out.update(recall=frac(out['detected'],y),prevention=frac(out['timely'],y),fbr=frac(out['false'],neg),
            excess=y-out['timely'])
    for k,tag,omit in [('delay_s','delay',True),('desk_plus_up_s','decision',False),('clear_if_veto_s','response',True)]:
        vals=[x[k] for x in data if not omit or (x['y'] and (tag!='response' or x['veto']))]
        if vals:
            out[tag+'_mean']=round(st.mean(vals),6)
            for p in (50,95,99):out[f'{tag}_p{p}']=round(pct(vals,p/100),6)
        else:
            for suffix in ['mean','p50','p95','p99']:out[tag+'_'+suffix]=''
    return out
def rolling(xs,mode,t,case,packet=None):
    """One desk, application-layer serialization and retry model. Zero-based ns."""
    assert mode in ('Rapid','Verified')
    g=xs[0]['group']
    rng=random.Random(52101+g)
    n=len(xs)
    times={'S2':[rng.randrange(60*N) for _ in xs], 'S3':[0]*n,
       'S4':[3*N*(i//4) for i in range(n)],'S5':[0]*n,'S6':[0]*n,
       'S7':[0]*n,'S7-wave':[4*N*(i//8) for i in range(n)],'S7-clean':[4*N*(i//8) for i in range(n)],'S8':[0 if i%2==0 else 2*N for i in range(n)]}[case]
    upbusy=downbusy=clock=0;pending=[];final={};retries=0
    def uplink(release,i,duplicate):
        nonlocal upbusy
        upbusy=max(release,upbusy)+(262144000 if case=='S6' else 0)
        ready=upbusy+ns(.1) if packet is None else packet[i][0]
        pending.append((ready,i,duplicate,'a'))
    for i in sorted(range(n),key=lambda k:times[k]):uplink(times[i],i,False)
    triggers=sorted(set(v+3*N for v in times)) if case in ('S7','S7-wave') else []
    duplicated=set()
    while pending or triggers:
        tick=min((p[0] for p in pending),default=10**19)
        if triggers and triggers[0]<=max(clock,tick):
            event=triggers.pop(0)
            for i in range(n):
                if times[i]+3*N==event and (i not in final or final[i][1]>event):
                    uplink(event,i,True);duplicated.add(i);retries+=1
            continue
        clock=max(clock,tick)
        # Verified processes A and B atomically, Rapid consumes A before ready audits.
        item=min((p for p in pending if p[0]<=clock),key=lambda p:(p[3],p[0],p[1],p[2]))
        pending.remove(item)
        start,i,dup,which=item
        x=xs[i];clock+=x[which]['ns']
        if mode=='Rapid':
            if which=='a':pending.append((clock,i,dup,'b'))
            else:continue
        else:
            clock+=x['b']['ns'];which='b'
        serial=packet[i][1]-ns(.1) if packet is not None else (2048000 if case=='S6' else 0)
        downbusy=max(downbusy,clock)+serial
        receipt=downbusy+ns(.1)
        if not dup:final[i]=(clock,receipt,x[which]['p']>=t[which])
    assert len(final)==n
    out=[]
    for i,x in enumerate(xs):
        desk,recv,yes=final[i]
        r=measure(x,yes,desk-times[i],2,recv-desk,int(i in duplicated))
        r['drain']=clock/N
        out.append(r)
    assert sum(r['extra'] for r in out)==retries
    return out
