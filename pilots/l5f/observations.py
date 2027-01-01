"""Validate record identities, inputs, complete logits and score commands without llama.cpp."""
import json, math
from statistics import median
from local import digest,stream
from scenarios import boards,MODELS,ABC,ROLES,prompt,truth
from fetch import manifest
from focused import message
from generation import verify

def collect_logs(raw,focus=False):
    data=boards()
    rows={}
    for m in MODELS:
        name=('focus-' if focus else '')+m
        meta=json.loads((raw/(name+'.json')).read_text())
        assert meta['weight']==manifest()[m][3] and meta['model']==m
        assert meta['nt']==8 and len(set(meta['affinity']))==8
        if not focus:
            assert meta['layers']==0 and meta['boards']==len(data)
        rec=stream(raw/(name+'.jsonl'))
        step=2 if focus else 4
        assert len(rec)==len(data)*step
        for n,r in enumerate(rec):
            b=data[n//step]; i=b['id']
            assert r['model']==m and r['id']==i
            if focus:
                shift=n%2
                role=ROLES[MODELS.index(m)]
                p=message(b,m,shift)
                assert r['shift']==shift
            else:
                role=ROLES[(i+n%4)%4]
                shift=0
                assert r['role']==role and r['step']==n%4
                p=prompt(m,b,role)
            assert r['sha']==digest(p) and r['prompt']==p
            assert 0<r['cached']<r['n']<512 and r['ns']>0
            assert len(r['ids'])==len(set(r['ids']))==3 and r['ids']==rec[0]['ids']
            z=r['logits']
            assert len(z)==3 and all(map(math.isfinite,z))
            idx=z.index(max(z))
            assert r['answer']==ABC[(idx+shift)%3]
            if focus: assert r['label']==ABC[idx]
            target=ABC[truth(b,role)]
            rows[m,shift if focus else role,i]=dict(id=i,model=m,role=role,shift=shift,answer=r['answer'],
                key=target,correct=int(target==r['answer']),tokens=r['n'],cached=r['cached'],ns=r['ns'])
    return rows

def describe(group):
    times=sorted(r['ns'] for r in group)
    return dict(n=len(times),correct=sum(r['correct'] for r in group),
                countA=sum(r['answer']=='A' for r in group),countB=sum(r['answer']=='B' for r in group),
                countC=sum(r['answer']=='C' for r in group),
                median_ms=round(median(times)/1e6,3),p95_ms=round(times[math.ceil(.95*len(times))-1]/1e6,3))

def accuracy(rows):
    return [dict(model=m,role=role,**describe([rows[m,role,i] for i in range(48)]))
             for m in MODELS for role in ROLES]
