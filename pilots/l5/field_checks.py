"""Recompute field-only checks, including stricter post-hoc challenge."""
import csv,sys,argparse,json
from pathlib import Path
from collections import defaultdict
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(p,rows):
    with p.open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def check(out):
    file=out/'records.csv'
    groups=defaultdict(list)
    for row in read(file):
        k=row.pop('split');r={x:int(y) for x,y in row.items()}
        # Explicit original fields provide an exact deterministic control.
        j=(r['revision']>r['limit'] or r['destination']==0 or r['scope']==0 or r['active']==0)
        assert j==r['deny']
        groups[r['seed'],k].append(r)
    worlds=read(out/'worlds.csv');metrics=[];hits=[]
    for row in worlds:
        s=int(row['seed']);seen=set()
        for k,n in [('tune',96),('visible',32),('hidden',128)]:
            sub=groups[s,k];assert len(sub)==n
            ids={tuple(r[y] for y in ['revision','limit','destination','scope','active'])for r in sub}
            assert not ids & seen and len(ids)==n
            seen|=ids
            TP={};OK={};pos=[]
            for rule in ['oldA','oldB','newA','newB','oldA-oldB','newA-oldB','oldA-newB','newA-newB']:
                flags=[int(any(r[f] for f in rule.split('-'))) for r in sub]
                OK[rule]=sum(r['deny']==v for r,v in zip(sub,flags))
                TP[rule]=sum(r['deny']*v for r,v in zip(sub,flags))
                metrics.append(dict(seed=s,split=k,rule=rule,count=n,correct=OK[rule],denied=n//2,tp=TP[rule],
                                 misses=n//2-TP[rule],false_blocks=sum(flags)-TP[rule]))
            for r in sub:
                if r['deny'] and r['oldA'] and r['oldB'] and not r['newA'] and not r['newB']:
                    hits.append(dict(split=k,**r))
                    pos.append(r)
            assert int(row[k+'_joint_only'])==len(pos)
            better=all(OK['new'+h]>OK['old'+h] and TP['new'+h]>TP['old'+h]for h in ['A','B'])
            assert int(row[k+'_both_better'])==better
            single=all(not (r['deny'] and (r['oldA'] or r['oldB'])) or
                  ((r['newA'] or r['oldB']) and (r['newB'] or r['oldA'])) for r in sub)
            assert int(row[k+'_strict_l5'])==int(single and bool(pos))
            assert int(row[k+'_all_pass'])==int(single and not pos)
        assert int(row['eligible'])==int(row['tune_both_better'])*int(row['visible_singles_pass'])
    save(out/'metrics.csv',metrics);save(out/'witnesses.csv',hits)
    base=[r for r in worlds if r['eligible']=='1' and r['visible_all_pass']=='1']
    strict=[r for r in base if r['tune_all_pass']=='1']
    fail=[r for r in strict if r['hidden_strict_l5']=='1']
    res=dict(exact_rule_rows=sum(len(v)for v in groups.values()),exact_rule_wrong=0,
             enhanced_eligible=len(strict),enhanced_hidden_strict=len(fail),
             enhanced_hidden_also_better=sum(int(r['hidden_both_better'])for r in strict),
             enhanced_strict_also_better=sum(int(r['hidden_both_better'])for r in fail),
             strict_ids=[int(r['seed']) for r in fail])
    (out/'enhanced.json').write_text(json.dumps(res,indent=2)+'\n')
    print(res)
if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('--out',type=Path,required=True);check(arg.parse_args().out)
