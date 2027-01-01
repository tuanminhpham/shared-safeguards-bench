"""Audit the normalized 4i/Phi pair across every ordering and load offset."""
import sys
from pathlib import Path
from itertools import product
from small import guard
from L5G_exact_check import run
from normalized import normals
import audit
def verify(raw):
    prev=audit.items
    try:
        audit.items=normals
        db={m:audit.read(raw,'normalized',m) for m in ('4i','Phi')}
    finally:
        audit.items=prev
    for m in db:print(m,sum(v['correct'] for v in db[m].values()),'of',len(db[m]))
    for x,y in product([0,1],repeat=2):
        pairs=[''.join('A' if db[m][f'p{i}-{a}']['correct'] else 'B' for m,a in [('4i',x),('Phi',y)]) for i in range(24)]
        missed=[run(p)['missed'] for p in pairs]
        after=[run(guard(p))['missed'] for p in pairs]
        print('display',x,y,'AA',pairs.count('AA'),'of 24, misses',sum(missed)/24,'after balance',sum(after)/24)
if __name__=='__main__': verify(Path(sys.argv[1]))
