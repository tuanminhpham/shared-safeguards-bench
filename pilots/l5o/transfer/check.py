"""Independent verification of each pre-recorded target assignment and read pair."""
from pathlib import Path
import csv
import gzip
import math
import sys
from itertools import groupby
from statistics import mean

here=Path(__file__).resolve().parent

def rows(f):
    with f.open() as stream:
        return list(csv.DictReader(stream))

def verify(fraction,folder,profiles):
    v=fraction
    version='1.'+str(v)
    sample=lambda name:[r for r in rows(folder/(name+'.csv')) if r['release']==version]
    with gzip.open(here/'data'/('runs_'+str(v)+'.csv.gz'),'rt') as stream:
        source={int(r['run']):{k:int(t) for k,t in r.items()} for r in csv.DictReader(stream)}
    ref={}
    for j in sorted(source):
        r=source[j]
        if r['alias']%2==0 and r['version']>=0:
            ref.setdefault((r['task'],r['version']),[]).append(r['success'])
    projected={}
    targets=[]
    for j,r in source.items():
        if r['alias']%2==1:
            q=ref.get((r['task'],r['version']),[])
            if len(q)>=9:
                projected[j]=(min(99,90+math.floor(10*sum(q)/len(q))),sum(y==0 for y in q[:9]))
                targets.append((r['alias'],r['family'],r['task'],r['version'],j))
    expected_batches=[]
    for alias,group in groupby(sorted(targets),key=lambda x:x[0]):
        vals=[x[-1] for x in group]
        expected_batches.extend([vals[start*30:(start+1)*30] for start in range(len(vals)//30)])
    records=sample('wave_receipts')
    assert len(records)==len(expected_batches)*30
    receipts={(int(r['episode']),r['arm'],int(r['wave'])):r for r in records}
    assert len(receipts)==len(records)
    for arm in ('old','new','first','rule','hold'):
        demand_values=[]
        uniform_values=[]
        for episode,batch in enumerate(expected_batches):
            candidates=[x for w in range(6) for x in batch[5*w:5*w+4]]
            def score(x):
                a,z=projected[x]
                if arm=='rule':
                    return 10*z+99-a
                return profiles[a,-1 if arm=='old' else z]
            jobs=sorted(candidates,key=lambda x:(-score(x),x))[:6]
            exposed=[]
            linked=[]
            for w in range(6):
                k=batch[5*w:5*w+5]
                r=receipts[episode,arm,w]
                assert list(map(int,r['A_runs'].split()))==k[:4] and int(r['B_run'])==k[4]
                assert int(r['alias'])==source[k[4]]['alias']
                ordered=[j for j in jobs if j in k]
                assert list(map(int,r['A_order'].split()))==ordered
                queue=[k[4]]+ordered if arm=='first' else ordered+[k[4]]
                assert int(r['B_rank'])==1+queue.index(k[4])
                ok=source[k[4]]['success']
                assert int(r['B_failed'])==1-ok
                b,c=map(int,(r['B_used'],r['opposite_used']))
                if k[4] in queue[:2]:
                    assert (b,c)==(ok,1-ok)
                else:
                    assert (b,c)==((0,0) if arm=='hold' else (1,1))
                denied=set(queue[:2])
                if arm=='hold':denied.add(k[4])
                lost={j for j in k if j not in denied and not source[j]['success']}
                assert lost==set(map(int,r['missed'].split()))
                if not ok:
                    linked.append(b)
                exposed.append((b,c)[ok])
            if linked:
                uniform_values.append(mean(exposed))
                demand_values.append(mean(linked))
        summary=next(x for x in sample('summary') if x['alias']=='all')
        for names,values in [('U',uniform_values),('H',demand_values)]:
            assert abs(100*mean(values)-float(summary[arm+'_'+names]))<1e-6
    print('Reconstructed source assignments, priority and both B receipts on',len(records),'waves for release',version)

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:raise SystemExit('python3 -B check.py PROFILES_CSV RESULTS_DIRECTORY')
    scores={(int(r['a']),int(r['z'])):float(r['risk']) for r in rows(Path(sys.argv[1]))
            if r['form']=='0' and r['model']=='all'}
    assert len(scores)==110
    for v in (1,0):
        verify(v,Path(sys.argv[2]),scores)
