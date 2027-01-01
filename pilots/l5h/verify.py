"""Fast independent checks of published counters, scenario example and source paths."""
from pathlib import Path
from records import open_csv
import json, csv, sys, math, tempfile, hashlib
from collections import Counter,defaultdict
from itertools import combinations
from example import example
from witness import main
def run(out):
    if not __debug__:raise RuntimeError("Enable assertions.")
    main()
    assert example()==json.load((out/'example.json').open())
    grid=defaultdict(lambda:defaultdict(int))
    for row in csv.DictReader((out/'prefix.csv').open()):
        k=(row['prefix'],row['arm'])
        sums=grid[k]
        for j in range(1,6):
            sums[j]+=int(row['k'+str(j)])
        sums['all']+=int(int(row['total'])>0)
        sums['short']+=int(int(row['k1'])>0)
        sums['masks']+=int(row['total'])
    assert {k:(z['short'],z['all']) for k,z in grid.items()}=={
       ('4i','4i'):(1419,2000),('4i','R1'):(1827,1827),('G3','4i'):(1449,2023),('G3','R1'):(1818,1818),
       ('R1','4i'):(1557,2036),('R1','R1'):(1894,1896)}
    for k in grid:assert grid[k]['masks']==sum(grid[k][i] for i in range(1,6))
    checks=defaultdict(Counter);seen=defaultdict(set)
    for r in csv.DictReader(open_csv(out/'new.csv')):
        k=r['person']+'-'+r['gate'];s=int(r['seed']);t=int(r['t'])
        assert (s,t) not in seen[k] and 90018<=s<=92609 and 1<=t<=12
        seen[k].add((s,t))
        for j in ('needs','needs1','needs2','needs3','needs4','needs5','full','physical','lost'):
            checks[k][j]+=int(r[j])
        for j in ('physical','psingle','lost'):
            if int(r[j]):checks[k][(j,s)]+=1
        if int(r['single'])==0 and int(r['lost']):
            checks[k]['hidden']+=1
            checks[k]['ideal']+=int(r['both'])
    assert len(seen)==7 and all(len(x)==31104 for x in seen.values())
    for label,m in [('4i-G1','4i'),('R1-G1','R1')]:
        ref=grid['4i',m];v=checks[label]
        for key,sub in [('psingle','short'),('physical','all')]:
            assert len([i for i in range(90018,92610) if v[key,i]])==ref[sub]
        assert v['physical']==ref['masks']
    a=checks['4i-G1']
    assert [a[j] for j in ['needs','needs1','needs2','needs3','needs4','needs5','full','hidden','ideal']]==[57609,55051,2531,27,0,0,4557,126,8]
    print('PASS. Independent physical counts, inclusion flags, capacity and deadline witness.')
if __name__=='__main__':run(Path(sys.argv[1]))
