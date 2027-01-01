"""Order sensitivity, exact expectation over the label assignment. No extra calls."""
from pathlib import Path
from itertools import product
from collections import defaultdict
from statistics import mean
from audit import read,write,aggregate
from cards import MODELS,MAIN
from small import evaluate
import sys

def main(raw,out):
    data={m:read(raw,'fixed',m) for m in MODELS}
    results=[]
    for i in range(120):
        pairs=list(product(MAIN,repeat=2))
        for name,arm in [(m,[(m,m)]) for m in MODELS]+[('shared',[(m,m) for m in MAIN]),
                     ('different',[(u,v) for u,v in pairs if u!=v]),('iid',pairs)]:
            for presentation,orders in [('opposite',[(0,1),(1,0)]),('common',[(0,0),(1,1)]),('independent',[(0,0),(1,0),(0,1),(1,1)])]:
                measures=[evaluate(data[m][f'f{i}-{j}']['correct'],data[n][f'f{i}-{k}']['correct'])
                          for m,n in arm for j,k in orders]
                results.append(dict(arm=name,presentation=presentation,notice=i,template=i%4,
                           **{k:mean(x[k] for x in measures) for k in ['acc','E','Y','AA','BB','donor']}))
    write(out/'order_cases.csv',results)
    write(out/'orders.csv',aggregate(results,['arm','presentation'],['acc','E','Y','AA','BB','donor']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
