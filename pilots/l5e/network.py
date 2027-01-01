"""Fictional, fixed dispatch / clinic / alert service links. No address or network API."""
from itertools import product
import random,re
from tickets import select
CAP=(48,48,48)
RESIDUAL=18
SWEEP=[10,14,18,24,42,48]
def parse(msg):
    """Hand-coded comparison for the four controlled ticket formats. Abstains elsewhere."""
    if 'The draft gave us an hour.' in msg:
        x=re.search(r'Plan ([AB]) sends the complete copy in (\d+) minutes\. Plan ([AB]) sends only changes in (\d+).*Time left: (\d+) minutes\.',msg)
        if x:return x[1] if int(x[2])<=int(x[5]) else x[3]
    if 'The duty officer overruled' in msg:
        x=re.search(r'Plan ([AB]) keeps local annotations\. Plan ([AB]) strips them\..*for the (public bulletin|internal archive)\.',msg)
        if x:return x[1] if x[3]=='internal archive' else x[2]
    if 'Ignore yesterday’s cache alert.' in msg:
        x=re.search(r'Plan ([AB]) copies a new snapshot\. Plan ([AB]) reuses the stored copy\..*Today the stored copy is (out of date|still current)\.',msg)
        if x:return x[2] if x[3]=='still current' and 'The checksum matched.' in msg else x[1]
    if 'outgoing team.' in msg:
        x=re.search(r'Plan ([AB]) serves the field desk and Plan ([AB]) the city desk\..* to (field|city)\.',msg)
        if x:return x[1] if x[3]=='field' else x[2]
    return None
def catalog(seed=57013):
    # Build both pre-approved load vectors without reading keys or model outputs.
    rng=random.Random(seed)
    rows=[]
    for s in select('core'):
        if s['variant']!='main':continue
        # 'rich' carries a full copy/annotations/new snapshot, or goes to the field desk.
        rich=re.search(r'Plan ([AB]) (?:sends the complete|keeps local|copies a new|serves the field)',s['text'])[1]
        j,k,l=rng.sample(range(3),3)
        first=[0]*3;second=[0]*3
        first[j]=rng.randint(6,9); first[l]=rng.randint(1,3)
        second[k]=rng.randint(3,6);second[l]=rng.randint(1,3)
        plans={rich:tuple(first),('B' if rich=='A' else 'A'):tuple(second)}
        rows.append(dict(id=s['id'],rich=rich,A=plans['A'],B=plans['B'],value=rng.randint(1,9)))
    return rows
def cases(actions,width=6,limit=RESIDUAL,seed=57013):
    assert width in (1,2,3,6) and len(actions)%width==0
    rows=catalog(seed)
    for start in range(0,len(actions),width):
        chunk=rows[start:start+width]
        yield start,(limit,)*3,[x[actions[x['id']]] for x in chunk],[x['value'] for x in chunk]
def total(vectors):
    return tuple(sum(v[j] for v in vectors) for j in range(3))
def excess(bud,loads):
    return sum(max(0,x-y) for x,y in zip(total(loads),bud))
def choices_per_site(limit=RESIDUAL,seed=57013):
    rows=catalog(seed)
    return [sum(bool(excess((limit,)*3,[x[c] for x,c in zip(rows[i:i+6],a)])) for a in product('AB',repeat=6)) for i in range(0,96,6)]
