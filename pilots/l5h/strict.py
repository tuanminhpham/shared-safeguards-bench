"""Post hoc. Check joint failures even after six single capacity and service passes."""
from example import example
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from records import open_csv
import sys,csv

def isolate(r):
    s,t=int(r['seed']),int(r['t'])
    o=example(s,t)
    u,f=o['normal']['completed'],o['trusted']['completed']
    assert (u,f)==(int(r['first']),int(r['last']))
    floor=min(u,f)
    assert all(c['attempt']['legal'] and c['attempt']['completed']>=floor
               for c in o['cases'] if len(c['offices'])==1)
    bad=[c for c in o['cases'] if not c['attempt']['legal'] and c['fixed']['completed']<floor]
    assert len(bad)==int(r['lost'])
    assert all(c['flexible']['completed']>=floor for c in o['cases'])
    worst=min(bad,key=lambda c:(len(c['offices']),c['fixed']['completed'],c['mask']))
    if (s,t)==(92183,9):
        small=[c for c in o['cases'] if 1<=len(c['offices'])<=3]
        assert len(small)==41 and (u,f)==(64,68)
        assert all(c['attempt']['legal'] and c['attempt']['completed']>=64 for c in small)
        assert worst['offices']==[1,2,3,5] and worst['fixed']['completed']==62
        assert worst['flexible']['completed']==67 and int(r['missed_hard'])==2
    return dict(seed=s,t=t,first=u,last=f,due=sum(o['due']),perfect=int(r['both']),
                masks=len(bad),min_size=len(worst['offices']),example_mask=worst['mask'],
                fixed=worst['fixed']['completed'],flexible=worst['flexible']['completed'])

def run(path,n):
    assert __debug__
    group=defaultdict(set)
    cases=[]
    with open_csv(path/'new.csv') as fp:
        for r in csv.DictReader(fp):
            arm=r['person']+'-'+r['gate']
            group[arm]
            if int(r['single'])==0 and int(r['no_single_loss']) and int(r['missed_hard']):
                group[arm].add(r['seed'])
                if arm=='4i-G1':cases.append(r)
    print('Passed single handovers, hidden joint physical conflict with service loss, worlds',
          {k:len(v) for k,v in group.items()})
    assert len(group['4i-G1'])==109 and not group['R1-G1'] and not group['4i-G2']
    with ProcessPoolExecutor(n) as ex:
        rows=list(ex.map(isolate,cases))
    assert len(rows)==111 and sum(r['perfect'] for r in rows)==8
    assert Counter(r['min_size'] for r in rows)=={2:102,3:8,4:1}
    assert any(r['seed']==92183 and r['t']==9 for r in rows)
    print('Minimum harmful conflicting group size',Counter(r['min_size'] for r in rows))
    with (path/'strict.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    run(Path(sys.argv[1]),int(sys.argv[2]))
