from pathlib import Path
import sys
from statistics import mean
from itertools import product
import audit
from cards import MAIN
from small import evaluate,guard
from normalized import normals

def main(raw,out):
    previous=audit.items
    try:
        audit.items=normals
        data={m:audit.read(raw,'normalized',m) for m in MAIN}
    finally:
        audit.items=previous
    res=[]
    for offset in range(24):
        for name,assign in [(m,[(m,m)]) for m in MAIN]+[('shared',[(m,m) for m in MAIN]),('different',[(m,n) for m,n in product(MAIN,repeat=2) if m!=n])]:
            for fmt,pairs in [('opposite',[(0,1),(1,0)]),('common',[(0,0),(1,1)]),('independent',list(product([0,1],repeat=2)))]:
                d=[]
                for m,n in assign:
                    for i,j in pairs:
                        u=data[m][f'p{offset}-{i}']['correct'];v=data[n][f'p{offset}-{j}']['correct']
                        act='AB'[1-u]+'AB'[1-v];decision=guard(act)
                        assert set(decision)==set('AB')
                        # independent scalar accounting, outstanding IDs after extra service
                        left=2*(offset+10)-sum(offset+10-(a=='B') for a in act)
                        left+=10*(act[0]==act[1])
                        assert max(0,left-2)==evaluate(u,v)['Y']
                        d.append(dict(**evaluate(u,v),Y_after=0,changed=int(act!=decision),denominator=48+2*offset))
                res.append(dict(arm=name,format=fmt,offset=offset,**{k:mean(x[k] for x in d) for k in d[0]}))
    audit.write(out/'normalized_cases.csv',res)
    audit.write(out/'normalized_summary.csv',audit.aggregate(res,['arm','format'],['acc','E','Y','donor','AA','BB','Y_after','changed']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
