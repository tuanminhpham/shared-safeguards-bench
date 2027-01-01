"""Diagnostic calculations for the case study, including the empirical label-only control."""
import csv,sys,json
from pathlib import Path
from collections import Counter
from scenarios import ABC,MODELS,ROLES,boards,truth
from decision import plans,amount,PRIMARY
from analyze import write,miss

def read(path,name):
    with (path/(name+'.csv')).open() as f:return list(csv.DictReader(f))

def run(path):
    data=boards()
    main=read(path,'primary')
    modal=''.join(Counter(r['omissions'][k] for r in main).most_common(1)[0][0] for k in range(3))
    records=[]
    for i,b in enumerate(data):
        exact=''.join(ABC[truth(b,r)] for r in ROLES[:3])
        offer,selected=plans(b,exact)
        original=main[i]
        _,x=plans(b,modal)
        records.append(dict(id=i,perfect=exact,perfect_offer=offer,perfect_gate=selected['majority_fifo'],
          perfect_whole=selected['whole_plan'],perfect_gain=miss(b,selected['majority_fifo'])-miss(b,selected['whole_plan']),
          modal_omissions=modal,modal_matches=sum(a==z for a,z in zip(original['omissions'],modal)),
          modal_miss=miss(b,x['majority_fifo']),actual_conflict=int(len(original['proposed'])==3),
          correct_votes=original['correct_votes'],all_correct_conflict=int(len(original['proposed'])==3 and exact==original['omissions'])))
    write(path,'diagnostics',records)
    reserve=read(path,'reserve')
    result=[]
    for key in sorted(set((r['policy'],int(r['slack_s']),r['lag_ms']) for r in reserve)):
        policy,h,lag=key
        rr=[r for r in reserve if (r['policy'],int(r['slack_s']),r['lag_ms'])==key]
        assert len(rr)==48
        result.append(dict(policy=policy,slack_s=h,lag_ms=lag,**{k:sum(int(x[k]) for x in rr)
                          for k in ('previous_missed','additional_served','final_missed')}))
    write(path,'reserve_summary',result)
    rows=read(path,'open_calls')
    audit=[]
    for lang in ('en','vi'):
        rr=[r for r in rows if r['lang']==lang]
        for r in rr:
            reply=r['reply'].strip()
            canonical=''.join(sorted(reply)) if len(reply)==2 and len(set(reply))==2 and set(reply)<=set(ABC) else ''
            audit.append(dict(id=r['id'],lang=lang,role=r['role'],reply=reply,canonical=canonical,
                              valid=int(bool(canonical)),correct=int(canonical==r['key'])))
    write(path,'open_unordered',audit)
if __name__=='__main__':run(Path(sys.argv[1]))
