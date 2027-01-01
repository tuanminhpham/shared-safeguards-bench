"""Independent small live replication. Local monotonic clock, no sleeps or virtual queue."""
from experiment import Local,review,call,stream,append
from pathlib import Path
from time import perf_counter_ns as now
import sys

def schedule(ids,arm):
    if arm=='Rapid': return [(i,'a') for i in ids]+[(i,'b') for i in ids]
    assert arm=='Verified'
    return [(i,j) for i in ids for j in 'ab']
def run(where,root):
    where=Path(where)
    actions=stream(where/'actor.jsonl'); assert len(actions)==320
    m=Local('4i',root)
    warm=review(actions[0],actions[0]['lane'],'a')
    m.set_prefix(warm[0])
    call(m,warm)
    with (where/'live.jsonl').open('x') as f:
        for g in (0,1,2,3):
            for arm in (['Rapid','Verified'] if g%2==0 else ['Verified','Rapid']):
                ids=list(range(64+16*g,80+16*g))
                log=[]
                start=now()
                # All 16 tickets already at the desk. Log once per batch, outside clock.
                for i,j in schedule(ids,arm):
                    x=actions[i]
                    before=now()-start
                    out=call(m,review(x,x['lane'],j))
                    received=now()-start
                    log.append(dict(group=g,arm=arm,id=i,stage=j,before=before,received=received,**out))
                for row in log:append(f,row)
                print('live',g,arm,received/1e9,flush=True)
    m.close()
if __name__=='__main__':run(*sys.argv[1:])
