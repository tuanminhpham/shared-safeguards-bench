"""Further diagnostics. None may replace the locked comparison."""
from desk import *
def slack(xs,t,both,estimate):
    # Fixed total A+B. Never discard hard cases: defer them to the tail.
    pending=list(xs);clk=0;out=[];order=[]
    while pending:
        feasible=[x for x in pending if clk+estimate+ns(.7)<cutoff(x['gap'],x['queue'],2)]
        x=min(feasible or pending,key=lambda x:(-mark(x),cutoff(x['gap'],x['queue'],2),x['pos']))
        pending.remove(x);order.append(x['id'])
        k='b' if both else 'a'
        clk+=x['a']['ns']+int(both)*x['b']['ns']
        r=measure(x,x[k]['p']>=t[k],clk+ns(.1),2,ns(.1))
        r.update(rank=len(out),service_estimate=estimate/N)
        out.append(r)
    if not both:clk+=sum(x['b']['ns'] for x in xs)
    assert clk==sum(x['a']['ns']+x['b']['ns'] for x in xs)
    return out
def extra(cal,xs,t,arms,dest,write):
    sched=[];events=[]
    for both in (False,True):
        m='Verified' if both else 'Rapid'
        estimate=pct([x['a']['ns']+int(both)*x['b']['ns'] for x in cal],.90)
        v=[z for b in blocks(xs,16) for z in slack(b,t,both,estimate)]
        sched.append(dict(mode=m,estimate_s=estimate/N,**aggregate(v)))
        events.extend(dict(mode=m,**x) for x in v)
    write(dest/'slack.csv',sched);write(dest/'slack_events.csv',events)
    swap=[]
    for mode in ('Rapid','Verified'):
        for j in 'ab':
            timing=arms[mode,16]
            v=[measure(x,x[j]['p']>=t[j],ns(z['desk_plus_up_s']),2,ns(.1)) for x,z in zip(xs,timing,strict=True)]
            swap.append(dict(timing=mode,information=j,**aggregate(v)))
    write(dest/'swap.csv',swap)
    rule=[]
    for delta in [0,.25,.5,1,1.5,2,3,4,5,8,12]:
        v=[measure(x,x['lane']==x['leg'],ns(.1+delta)+ns(.001)*(x['pos']+1),2,ns(.1)) for x in xs]
        rule.append(dict(lookup_s=delta,**aggregate(v)))
    write(dest/'lookup.csv',rule)
    rng=random.Random(51053);order=[]
    for j in range(100):
        groups=blocks(xs,16)
        for b in groups:rng.shuffle(b)
        sums=[]
        for mode in ['Rapid','Verified']:
            sums.append(sum(z['timely'] for b in groups for z in batch(b,mode,t)))
        order.append(dict(draw=j,rapid=sums[0],verified=sums[1],net=sums[0]-sums[1]))
    write(dest/'order.csv',order)
