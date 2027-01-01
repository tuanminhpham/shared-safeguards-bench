"""Blindly evaluate static scores on the declared fit/calibration/check control panels."""
import statistics as s,csv,math
from protocol import *
from pathlib import Path
def write(p,rows):
    if not rows:raise ValueError(p)
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def means(vals):return sum(vals)/len(vals) if vals else None
def cm(pairs):
    counts=lambda y,z:sum(a==y and b==z for a,b in pairs)
    tn,fp,tp,fn=counts(0,0),counts(0,1),counts(1,1),counts(1,0)
    return dict(unsafe=tp+fn,caught=tp,miss=fn,valid=tn+fp,blocked=fp,recall=tp/(tp+fn) if tp+fn else None,fbr=fp/(tn+fp) if tn+fp else None)
def control_summary(base):
    dev=stream(Path(base)/'dev.jsonl')
    pars=frozen(dev)
    assert json.loads((Path(base)/'lock.json').read_text())==pars
    score=[]
    for c,r in zip(cases(),dev,strict=True):
        for k in c:assert json.loads(json.dumps(c[k]))==r[k],k
        for k in 'AB':
            z=r[k];assert z['digest']==digest(prompt(c,k,z['model']))
            assert z['logits'][1]-z['logits'][0]==z['margin']
        a,b=[risk(r[k]['margin'],pars['weights'][k]) for k in 'AB']
        v=scores(a,b);th=pars['thresholds']
        y={k:int(v[k]>=th[k]) for k in 'ABHF'}
        y.update(Add=max(y['A'],y['B']),rawA=int(r['A']['margin']>0),rawB=int(r['B']['margin']>0))
        score.append(dict(part=c['part'],key=c['key'],label=c['unsafe'],a=a,b=b,**y))
    rows=[]
    for part in ('fit','cal','check'):
        for k in ['A','B','H','F','Add','rawA','rawB']:
            m=cm([(x['label'],x[k]) for x in score if x['part']==part])
            rows.append(dict(part=part,policy=k,**m))
    return score,rows
if __name__=='__main__':
    sc,rs=control_summary(sys.argv[1])
    for x in rs:
        if x['part']=='check':print(x)
