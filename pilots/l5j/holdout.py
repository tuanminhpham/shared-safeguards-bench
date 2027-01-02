"""Targeted paired replication. No optimization over office, card or seed."""
from replay import ROOT, prefix, cards, score, write, loss, ProcessPoolExecutor
from display import typ
from itertools import product
from collections import Counter,defaultdict
from pathlib import Path
import sys,os,hashlib

def one(seed):
    out=[]
    for mix in (True,False):
        data=prefix(seed,mix)
        keys=[cards.keyname(k) for o,k,p in data]
        pair=['l11110','l11112']
        pos=[keys.index(k) for k in pair] if set(pair)<=set(keys) else []
        before=[];after=[];bad=[]
        for i,(o,k,p) in enumerate(data):
            name=keys[i]
            x,y=(score(m)[name]['order'][0] for m in ('Phi','4i'))
            new=pair[1-pos.index(i)] if i in pos else name
            w=score('4i')[new]['order'][0]
            if i in pos:
                assert x in cards.good(k) and y in cards.good(k) and w in cards.good(k)
                assert y!=w
                # A fixed non-model table can emulate the same changes at these two keys.
                mimic={'l11110':0,'l11112':1}
                assert (y,w)==(mimic[name],mimic[new])
            # Stable semantic tie-breaking sees the same physical state.
            assert min(cards.good(k))==min(cards.good(tuple(map(int,new[1:]))))
            bad.append(p not in cards.good(k))
            before.append(typ(x,y,p));after.append(typ(x,w,p))
        for rule in ('match','rubric'):
            def encode(l):
                return ''.join('C' if z and rule=='rubric' else v for z,v in zip(bad,l))
            u,v=map(encode,(before,after))
            def burden(s):return (s.count('A')+s.count('C'),s.count('B')+s.count('C'))
            aa,bb=burden(u);a2,b2=burden(v)
            keep=bool(pos) and (aa,bb)==(a2,b2) and not any(bad[i] for i in pos)
            out.append(dict(panel='mix' if mix else 'ref',rule=rule,seed=seed,duration=1+seed//3%3,
                  i=pos[0] if pos else -1,j=pos[1] if pos else -1,eligible=int(keep),
                  before=u,after=v,oldA=aa,oldB=bb,newA=a2,newB=b2,
                  union=24-u.count('N'),newUnion=24-v.count('N')))
    return out

def main():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    for name in ('INPUT.sha256','HOLDOUT.sha256'):
        for line in (ROOT/name).read_text().splitlines():
            hexd,rel=line.split();assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==hexd
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'recomputed'
    dest.mkdir(exist_ok=True,parents=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=int(os.getenv('J_WORKERS','3'))) as pool:
        for rr in pool.map(one,range(216000,218592),chunksize=36):rows+=rr
    write(dest/'holdout.csv',rows)
    panel=[];grid=[]
    for name,rule in product(('mix','ref'),('match','rubric')):
        rr=[r for r in rows if (r['panel'],r['rule'])==(name,rule)]
        assert len(rr)==2592
        elig=[i for i in rr if i['eligible']]
        def changed(h,e,i):
            return int(i['newUnion']<=2*h-e)-int(i['union']<=2*h-e) if max(i['oldA'],i['oldB'])<=h else 0
        for h in range(25):
            for e in range(h+1):
                counts=Counter(changed(h,e,i) for i in elig)
                grid.append(dict(panel=name,rule=rule,H=h,E=e,losses=counts[-1],restored=counts[1]))
        cases=[i for i in elig if changed(14,7,i)]
        panel.append(dict(panel=name,rule=rule,total=len(rr),both_inputs=sum(i['i']>=0 for i in rr),
           equal_valid=len(elig),changed_union=sum(i['union']!=i['newUnion'] for i in elig),
           lost14=sum(changed(14,7,i)<0 for i in cases),restored14=sum(changed(14,7,i)>0 for i in cases),
           first_half=sum(i['seed']<217296 for i in cases),second_half=sum(i['seed']>=217296 for i in cases),
           d1=sum(i['duration']==1 for i in cases),d2=sum(i['duration']==2 for i in cases),d3=sum(i['duration']==3 for i in cases),
           at12=sum(bool(changed(12,6,i)) for i in elig)))
    write(dest/'holdout_grid.csv',grid);write(dest/'holdout_summary.csv',panel)
    print((dest/'holdout_summary.csv').read_text(),end='')
if __name__=='__main__':main()
