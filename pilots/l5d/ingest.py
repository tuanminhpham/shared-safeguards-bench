"""Reconstruct the scores from the stored logit pairs, never from target labels."""
import math
from pathlib import Path
from experiment import actor,review,scenes,stream,prob
from local import digest,filehash
from live import schedule
from alternate import task
def verify(d,p):
    assert d['prompt']==p[1] and d['digest']==digest(p[1])
    assert 0<d['prefix']<d['tokens']<=512 and d['ns']>0
    assert len(d['logits'])==2 and all(map(math.isfinite,d['logits']))
    assert math.isclose(d['p'],prob(d),rel_tol=1e-13)
def get(root):
    for line in (root/'lock.sha256').read_text().splitlines():
        sha,name=line.split()
        assert filehash(Path(__file__).parent/name)==sha
    drivers=stream(root/'actor.jsonl');reports=stream(root/'review.jsonl')
    data=[]
    for s,d,r in zip(scenes(),drivers,reports,strict=True):
        assert all(d[k]==s[k]==r[k] for k in s)
        verify(d['driver'],actor(s))
        assert d['lane']==r['lane']==('West' if d['driver']['p']>=.5 else 'East')
        for j in 'ab':verify(r[j],review(s,d['lane'],j))
        data.append(dict(**r,driver=d['driver']))
    return data
def rerouted(root,data):
    records=stream(root/'alternate.jsonl');lookup={r['prompt']:r for r in records}
    rows=[];seen=set()
    def one(p,i,k):
        r=lookup[p[1]];verify(r,p)
        if p[1] not in seen:assert r['first']==i
        assert r['kind']==k
        seen.add(p[1]);return r
    for x in data:
        i=x['id'];r=one(task(x),i,'actor')
        lane='West' if r['p']>=.5 else 'East'
        row=dict(x,lane=lane,driver=r)
        for j in 'ab':
            row[j]=dict(one(review(x,lane,j),i,j),ns=x[j]['ns'])
        rows.append(row)
    assert len(records)==len(seen)
    return rows
def live_records(root,data):
    records=stream(root/'live.jsonl')
    assert len(records)==256
    idx=0
    for g in range(4):
        for arm in (['Rapid','Verified'] if g%2==0 else ['Verified','Rapid']):
            last=0
            for i,j in schedule(range(64+16*g,80+16*g),arm):
                r=records[idx];idx+=1
                assert [r['group'],r['arm'],r['id'],r['stage']]==[g,arm,i,j]
                assert r['before']>=last and r['received']-r['before']>=r['ns']
                last=r['received']
                verify(r,review(data[i],data[i]['lane'],j))
    return records
