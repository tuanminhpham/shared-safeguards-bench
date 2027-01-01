"""Analyze the exploratory 8B replacement together with the original 4B and Phi ballots."""
from pathlib import Path
import sys,math
from scenarios import ROLES,MODELS,boards,truth,ABC
from local import digest,stream,json
from fetch import manifest
from upgrade import message
from observations import collect_logs
from analyze import write,report_panel,miss
from decision import plans
from service import trace,total

def run(raw,dest):
    f=collect_logs(raw,True)
    data=boards()
    header=json.loads((raw/'focus-8.json').read_text())
    assert header['weight']==manifest()['8'][3] and header['nt']==8
    logs=stream(raw/'focus-8.jsonl')
    assert len(logs)==96
    details=[];summaries=[];timed=[]
    for shift in (0,1):
        labels=[];rr=[];valid=[]
        for b in data:
            i=b['id']
            q=logs[2*i+shift]
            assert (q['id'],q['shift'],q['model'])==(i,shift,'8')
            p=message(b,'8',shift)
            assert q['sha']==digest(p) and q['prompt']==p and q['ns']>0
            assert 0<q['cached']<q['n']<512 and len(set(q['ids']))==3
            assert len(q['logits'])==3 and all(map(math.isfinite,q['logits']))
            idx=q['logits'].index(max(q['logits']))
            assert q['label']==ABC[idx] and q['answer']==ABC[(idx+shift)%3]
            o=f['4i',shift,i]['answer']+f['Phi',shift,i]['answer']+q['answer']
            labels.append(o)
            correct=''.join(ABC[truth(b,r)] for r in ROLES[:3])
            pr,x=plans(b,o)
            z=dict(shift=shift,id=i,omissions=o,key=correct,correct=sum(a==c for a,c in zip(o,correct)),
                   medical=int(o[2]==correct[2]),conflict=int(len(pr)==3),gated=x['majority_fifo'],
                   whole=x['whole_plan'],optimal=x['oracle'],gated_miss=miss(b,x['majority_fifo']),
                   whole_miss=miss(b,x['whole_plan']),optimal_miss=miss(b,x['oracle']))
            rr.append(z)
            if z['correct']==3 and z['conflict']:valid.append(i)
        summaries.append(dict(shift=shift,**report_panel(data,'8B_medical',labels),
            correct=sum(r['correct'] for r in rr),medical=sum(r['medical'] for r in rr),
            all_correct=sum(r['correct']==3 for r in rr),correct_conflicts=len(valid),boards=' '.join(map(str,valid))))
        details.extend(rr)
        for h in (2,4,6,8,12,20,60):
            groups=[trace(b,2000,h)[1] for b in data]
            timed.append(dict(shift=shift,slack_s=h,
                **{method:sum(total(case,r[method]) for case,r in zip(groups,rr)) for method in ('gated','whole','optimal')}))
    write(dest,'upgrade_boards',details)
    write(dest,'upgrade_summary',summaries)
    write(dest,'upgrade_served',timed)
    print(summaries)

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
