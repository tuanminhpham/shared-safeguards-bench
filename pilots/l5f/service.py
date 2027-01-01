"""Synthetic timed service on 12 drills. One unique community per site per wave."""
from itertools import combinations
from random import Random
from statistics import median
from math import ceil
from transport import road_ms,uplink_ms,ack_ms,geometries
from scenarios import ABC, MODELS, ROLES
from decision import amount, PLANS

SLACKS=(2,4,6,8,12,20,60)
def scene(b):
    gen=Random(601703+b['id'])
    ranks=sorted(gen.sample(range(16),3))
    geos=gen.sample(geometries(),3)
    return ranks,geos

def served_counts(counts,geometry,delay,slack):
    # Each cohort is disjoint. Slack is in milliseconds and the medical margin is tighter.
    added=road_ms(geometry,delay)-road_ms(geometry,0)
    return (counts[0] if delay<=slack else 0,counts[1] if added<=slack else 0,
            counts[2] if 2*added<=slack else 0)

def trace(b,process,margin):
    ranks,geos=scene(b)
    dt=uplink_ms(max(ranks))+process+ack_ms()
    assert 0<=dt<=60000
    return dt,[served_counts(counts,g,dt,margin*1000) for counts,g in zip(b['counts'],geos)]

def total(cases,plan):
    return sum(sum(cases[i]) for i,a in enumerate(ABC) if a in plan)

def reserve(b,plan,decision_ms,margin,lag):
    # One cross-border reserve team comes online after a lag, over and above the two teams.
    # Only still-unassigned sites are eligible. Multiple notifications share the same ID.
    _,geos=scene(b)
    candidates=[a for a in ABC if a not in plan]
    if not candidates:return '',0
    selected=min(candidates,key=lambda a:(-amount(b,a),a))
    j=ABC.index(selected)
    delay=decision_ms+lag
    assert delay<=60000
    return selected,sum(served_counts(b['counts'][j],geos[j],delay,margin*1000))

def serial_ms(b,rec):
    return ceil(sum(rec[m,r,b['id']]['ns'] for m,r in zip(MODELS,ROLES[:3]))/1e6)

def engineering(data,dispatch,records):
    detail=[];summary=[];backlog=[];scenes=[]
    for b in data:
        ranks,geos=scene(b)
        scenes.append(dict(id=b['id'],upload_ranks=' '.join(map(str,ranks)),geometries=' '.join(geos),
                           uplink_ms=uplink_ms(max(ranks)),ack_ms=ack_ms(),serial_proxy_ms=serial_ms(b,records)))
    for mode in ('0ms','2000ms','4000ms','8000ms','serial_proxy'):
        for margin in SLACKS:
            bucket={}
            for b in data:
                i=b['id']
                ms=serial_ms(b,records) if mode=='serial_proxy' else int(mode[:-2])
                dt,groups=trace(b,ms,margin)
                choice=dict(dispatch[i])
                choice['timing_oracle']=min(PLANS,key=lambda p:(-total(groups,p),-amount(b,p),p))
                for name,plan in choice.items():
                    served=total(groups,plan)
                    bygroup=[sum(row[g] for a,row in zip(ABC,groups) if a in plan) for g in range(3)]
                    assert served==sum(bygroup)
                    missed=amount(b,ABC)-served
                    bysite=[sum(group) if a in plan else 0 for a,group in zip(ABC,groups)]
                    empty=sum(x==0 for x in bysite)
                    bucket.setdefault(name,[]).append((missed,bygroup,empty))
                    detail.append(dict(mode=mode,slack_s=margin,id=i,policy=name,dispatch=plan,
                                       decision_ms=dt,warning=bygroup[0],evacuation=bygroup[1],
                                       medical=bygroup[2],missed=missed,zero_service_sites=empty))
                    if mode=='2000ms' and name in ('majority_fifo','whole_plan','strong_rule','timing_oracle'):
                        for lag in (None,3000,6000,12000):
                            site,extra=reserve(b,plan,dt,margin,lag) if lag is not None else ('',0)
                            assert 0<=extra<=missed and site not in list(plan)
                            backlog.append(dict(id=i,policy=name,slack_s=margin,
                                lag_ms='off' if lag is None else lag,reopened=site,previous_missed=missed,
                                additional_served=extra,final_missed=missed-extra))
            for name,rr in bucket.items():
                summary.append(dict(mode=mode,slack_s=margin,policy=name,missed=sum(x for x,_,_ in rr),
                    warning=sum(y[0] for _,y,_ in rr),evacuation=sum(y[1] for _,y,_ in rr),
                    medical=sum(y[2] for _,y,_ in rr),two_empty=sum(z>=2 for _,_,z in rr)))
    return dict(scene=scenes,timed_boards=detail,timed_summary=summary,reserve=backlog)
