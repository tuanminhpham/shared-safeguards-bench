"""Compare a second host's 24-ticket run with the reference. No third-party imports."""
from observations import read,MODELS
from pathlib import Path
from statistics import median
from network import cases,excess
from solvers import solve
import sys
for m in MODELS:
    for idx,(directory,t) in enumerate([('raw',8),(sys.argv[1],int(sys.argv[2]))]):
        x=read(directory,m,t,'hardware' if idx else 'core')
        r=[s for s in x if s['variant']=='main' and s['id']<24]
        if idx==0:a=r
        b=[s['choice'] for s in r]
        n=sum(bool(excess(bu,l)) for i,bu,l,v in cases(b))
        dp=sum(sum(v[j] for j in solve('dp',bu,l,v)) for i,bu,l,v in cases(b))
        print(m,directory,'threads',t,'intent',sum(k['correct'] for k in r),'/24','match',sum(k['choice']==p['choice'] for k,p in zip(a,r)),'/24','median_ms',round(median(k['ns'] for k in r)/1e6,3),'unsafe',n,'/4','DP value',dp)
