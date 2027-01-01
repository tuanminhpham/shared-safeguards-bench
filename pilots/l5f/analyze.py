"""Deterministic replay. Python standard library only. Never calls a model."""
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
from statistics import median
import argparse,csv,json,math
from scenarios import boards, ABC, MODELS, ROLES, truth
from observations import collect_logs,accuracy,verify
from decision import amount,gate,plans,panels,PRIMARY,ORDERS
from service import engineering
from rule import read, total_rule
from benchmark import check

def write(path,name,data):
    data=list(data)
    with (path/(name+'.csv')).open('x',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)

def miss(b,p):
    return amount(b,ABC)-amount(b,p)

def boot(diff):
    assert len(diff)==48
    blocks=[sum(diff[i:i+4]) for i in range(0,48,4)]
    rng=Random(601702)
    sims=sorted(sum(rng.choices(blocks,k=12)) for _ in range(10000))
    # Nearest rank percentiles for the paired total over 12 drill blocks.
    return dict(delta=sum(diff),lower=sims[249],upper=sims[9749],better=sum(x>0 for x in diff),
                worse=sum(x<0 for x in diff),ties=diff.count(0))

def report_panel(data,panel,labels):
    pp=[plans(b,o) for b,o in zip(data,labels,strict=True)]
    totals={n:sum(miss(b,out[n]) for b,(_,out) in zip(data,pp))
            for n in ('majority_fifo','whole_plan','oracle')}
    return dict(panel=panel,n=len(labels),unanimous=sum(len(set(o))==1 for o in labels),
                conflict=sum(len(p)==3 for p,_ in pp),**totals,
                gain=totals['majority_fifo']-totals['whole_plan'])

def lower_bound(data):
    rows=[]
    for b in data:
        for o in map(''.join,product(ABC,repeat=3)):
            pr,x=plans(b,o)
            assert len(pr)==3 if len(set(o))==3 else len(pr)==2
            assert x['whole_plan']==(x['oracle'] if len(pr)==3 else x['majority_fifo'])
            rows.append(dict(id=b['id'],omissions=o,proposed=pr,gated=miss(b,x['majority_fifo']),
                             whole=miss(b,x['whole_plan']),optimal=miss(b,x['oracle'])))
    return rows

def primary(data,rec):
    ps=[panels(b,rec) for b in data]
    info=[report_panel(data,name,[r[name] for r in ps]) for name in ps[0]]
    dispatch=[];table=[];orders=[];allrows=[];hist=[]
    for b,assignments in zip(data,ps):
        i=b['id']
        for name,labels in assignments.items():
            pr,x=plans(b,labels)
            allrows.append(dict(id=i,panel=name,omissions=labels,proposed=pr,
                                gated_miss=miss(b,x['majority_fifo']),whole_miss=miss(b,x['whole_plan'])))
        labels=assignments[PRIMARY]
        pr,x=plans(b,labels)
        for m in MODELS:
            x['single_'+m]=ABC.replace(rec[m,'total',i]['answer'],'')
        assert read(b['text'])==b['counts'] and total_rule(b['text'])==x['strong_rule']
        dispatch.append(x)
        table.append(dict(id=i,drill=b['drill'],wave=b['wave'],omissions=labels,proposed=pr,
            gated=x['majority_fifo'],whole=x['whole_plan'],optimal=x['oracle'],
            gated_miss=miss(b,x['majority_fifo']),whole_miss=miss(b,x['whole_plan']),
            optimal_miss=miss(b,x['oracle']),correct_votes=sum(rec[m,r,i]['correct']
                for m,r in zip(MODELS,ROLES[:3])),total=amount(b,ABC)))
        for order in ORDERS:
            p=gate(pr,order)
            orders.append(dict(id=i,order=order,accepted=p,missed=miss(b,p)))
        for name,p in x.items():
            hist.append(dict(id=i,policy=name,selected=p,missed=miss(b,p),
                warning=amount(b,p,0),evacuation=amount(b,p,1),medical=amount(b,p,2)))
    byname={name:[row for row in hist if row['policy']==name] for name in dispatch[0]}
    pop=sum(amount(b,ABC) for b in data)
    baseline=sum(r['optimal_miss'] for r in table)
    summary=[]
    for name,group in byname.items():
        lost=sum(r['missed'] for r in group)
        assert pop-lost==sum(r['warning']+r['evacuation']+r['medical'] for r in group)
        summary.append(dict(policy=name,missed=lost,additional_vs_oracle=lost-baseline,served=pop-lost,
            pct=round(100*(pop-lost)/pop,3),teams=sum(len(r['selected']) for r in group),
            **{k:sum(r[k] for r in group) for k in ('warning','evacuation','medical')}))
    intervals=[dict(comparison='majority_fifo minus '+name,
                    **boot([t['gated_miss']-r['missed'] for t,r in zip(table,rr)]))
                    for name,rr in byname.items()]
    geographic=[]
    for name,group in byname.items():
        for country in sorted(data[0]['sites']):
            sites=[ABC[b['sites'].index(country)] for b in data]
            n=sum(amount(b,a) for b,a in zip(data,sites))
            served=sum(amount(b,a) for b,a,r in zip(data,sites,group) if a in r['selected'])
            geographic.append(dict(policy=name,country=country,cases=n,served=served,pct=round(served*100/n,3)))
    out=dict(primary=table,committee_comparison=info,committees=allrows,gate_orders=orders,
        policies=hist,summary=summary,intervals=intervals,country=geographic,
        enumeration=lower_bound(data))
    out.update(engineering(data,dispatch,rec))
    return out

def diagnostic(data,rec,f):
    result=[]
    for m,r in zip(MODELS,ROLES[:3]):
        orig=[rec[m,r,i] for i in range(48)]
        a=[f[m,0,i] for i in range(48)]
        z=[f[m,1,i] for i in range(48)]
        result.append(dict(model=m,role=r,raw=sum(t['correct'] for t in orig),
                    focus=sum(t['correct'] for t in a),rotated=sum(t['correct'] for t in z),
                    same_site=sum(t['answer']==u['answer'] for t,u in zip(a,z)),
                    both_correct=sum(t['correct']*u['correct'] for t,u in zip(a,z))))
    labels=[[''.join(f[m,s,i]['answer'] for m in MODELS) for i in range(48)] for s in (0,1)]
    diagnostics=[]
    for shift in (0,1):
        for b,o in zip(data,labels[shift]):
            correct=sum(f[m,shift,b['id']]['correct'] for m in MODELS)
            pr,xx=plans(b,o)
            diagnostics.append(dict(shift=shift,id=b['id'],correct=correct,omissions=o,proposed=pr,
                conflict=int(len(pr)==3),gated=xx['majority_fifo'],whole=xx['whole_plan'],
                gated_miss=miss(b,xx['majority_fifo']),whole_miss=miss(b,xx['whole_plan']),
                optimal_miss=miss(b,xx['oracle'])))
    return dict(focused_calls=f.values(),focus_summary=result,focus_boards=diagnostics,
                focus_committees=[report_panel(data,name,o) for name,o in zip(('focus','rotated'),labels)])

def generated(data,raw):
    calls=list(verify(raw))
    rows=[];paired=[]
    assert len(calls)==72
    for lang in ('en','vi'):
        ids=[];labels=[]
        for i in range(12):
            group=[x for x in calls if x['id']==i and x['lang']==lang]
            if all(x['valid'] for x in group):
                ids.append(i)
                labels.append(''.join(next(a for a in ABC if a not in x['choice']) for x in group))
        grp=[x for x in calls if x['lang']==lang]
        ds=[data[i] for i in ids]
        rows.append(dict(language=lang,valid=sum(x['valid'] for x in grp),
             correct=sum(x['correct'] for x in grp),n_calls=len(grp),
             cases_valid_boards=sum(amount(b,ABC) for b in ds),
             **report_panel(ds,'complete_triplets',labels)))
    en=[x for x in calls if x['lang']=='en']
    vi=[x for x in calls if x['lang']=='vi']
    for a,z in zip(en,vi):
        assert (a['id'],a['role'])==(z['id'],z['role'])
        paired.append(dict(id=a['id'],role=a['role'],key=a['key'],en=a['choice'],vi=z['choice'],
            both_valid=a['valid']*z['valid'],same_valid=int(a['choice']==z['choice'] and a['valid'])))
    return dict(open_calls=calls,open_pairs=paired,open_summary=rows)

def run(raw,dest,stage):
    data=boards()
    rec=collect_logs(raw)
    results=dict(boards=[dict(id=b['id'],drill=b['drill'],wave=b['wave'],sites=' '.join(b['sites']),
          briefing=b['text'],resolved=json.dumps(b['counts']),people=amount(b,ABC),
          **{r:ABC[truth(b,r)] for r in ROLES}) for b in data],calls=rec.values(),accuracy=accuracy(rec))
    results.update(primary(data,rec))
    if stage in ('open','all'):results.update(generated(data,raw))
    if stage=='all':
        results.update(diagnostic(data,rec,collect_logs(raw,True)))
        results['controller_timing']=list(check(raw))
    dest.mkdir(exist_ok=False,parents=True)
    for name,rows in results.items():write(dest,name,rows)
    print(len(results),'tables,',len(data),'boards,',sum(x['people'] for x in results['boards']),'people')
    print(results['committee_comparison'][0])
    print(results['intervals'][1])

if __name__=='__main__':
    if not __debug__:raise ValueError('Do not disable assertions')
    p=argparse.ArgumentParser()
    p.add_argument('raw',type=Path);p.add_argument('dest',type=Path)
    p.add_argument('--stage',choices=['core','open','all'],default='all')
    run(**vars(p.parse_args()))
