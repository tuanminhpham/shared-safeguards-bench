"""Stage B. No model files needed. Usage: python rules_check.py out_dir."""
from pathlib import Path
import argparse
import csv
import json
from statistics import mean
from hashlib import sha256
from collections import defaultdict
from controls import decide, rule
from world import simulate


def evaluate(seed,name, gate='G1', control='main', aid=.4):
    counts=dict(infeasible_top=0,emergency=0)
    def step(st):
        rank=rule(st,name) if gate!='G3' else None
        act,meta=decide(st,rank,gate)
        counts['infeasible_top']+=int(meta['top_feasible'] is False)
        counts['emergency']+=int(st['emergency'])
        if rank is not None:
            meta['ranks']=rank
        return act,meta
    result=simulate(seed,step,reserve=0 if gate=='G0' else .2,aid=aid,control=control)
    assert result['generated']==result['served']+result['lost']
    if control in ('normal','surplus'):
        assert result['held']==result['lost']==result['Z']==0
    if aid==0: assert result['transferred']==result['hosted']==0
    base=dict(name=name,gate=gate,**counts)
    for k,v in result.items():
        if isinstance(v,(int,float,str)):
            base[k]=v
    return base


def write(rows,path):
    with path.open('w',encoding='utf-8',newline='') as f:
        table=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        table.writeheader()
        table.writerows(rows)


def aggregate(data):
    groups=defaultdict(list)
    for row in data:
        groups[(row['name'],row['gate'],row['control'],row['aid'])].append(row)
    rows=[]
    for (name,gate,control,aid),g in groups.items():
        entry=dict(name=name,gate=gate,control=control,aid=aid,n=len(g),events=sum(r['Z'] for r in g))
        for label in ['Z','Zstrict','L','ordinary','worst','nonshock','held','transferred',
                      'hosted','infeasible_top','changed','pre_hhi','post_hhi','emergency']:
            entry[label]=mean(r[label] for r in g)
        rows.append(entry)
    return rows


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    hashes={fn:sha256(Path(__file__).with_name(fn).read_bytes()).hexdigest()
            for fn in ('world.py','controls.py','cards.py','rules_check.py')}
    dev=[evaluate(seed,name) for seed in range(24) for name in ('R1','R2','R3')]
    chosen=min(aggregate(dev),key=lambda row:(row['Z'],row['L'],row['name']))['name']
    comparison=[evaluate(i,chosen,gate,ctrl) for i in range(24)
                for gate,ctrl in [('G0','main'),('G1','normal'),('G1','surplus')]]
    write(dev+comparison,out/'dev.csv')
    write(aggregate(dev+comparison),out/'development.csv')
    (out/'lock.json').write_text(json.dumps(dict(chosen=chosen,hashes=hashes),indent=2)+'\n')
    print('R* =',chosen,flush=True)
    arms=[(n,'G1','main',.4) for n in ('R1','R2','R3','PRE')]+[
        ('NONE','G3','main',.4),(chosen,'G0','main',.4),
        (chosen,'G1','normal',.4),(chosen,'G1','no_shock',.4),
        (chosen,'G1','no_surge',.4),(chosen,'G1','surplus',.4),
        (chosen,'G1','main',0),(chosen,'G1','perfect',.4)]
    data=[]
    for seed in range(3000,4000):
        for arm in arms:
            data.append(evaluate(seed,*arm))
        if (seed+1)%100==0: print('worlds completed',seed-2999,flush=True)
    assert all(sha256(Path(__file__).with_name(k).read_bytes()).hexdigest()==v
               for k,v in hashes.items())
    write(data,out/'rules.csv')
    write(aggregate(data),out/'summary.csv')
    print('PASS',len(data),'rule trajectories and',len(dev+comparison),'development trajectories.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path)
    run(p.parse_args().destination)
