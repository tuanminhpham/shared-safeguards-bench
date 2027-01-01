"""Manipulate dependence while preserving every organization's marginal proposal."""
from pathlib import Path
from collections import Counter
from statistics import mean
import sys
from cards import MAIN,observe,keyname
from controls import rule,decide
from loop import ranking
from world import simulate
from audit import read,write,paired,aggregate
def concentration(st,a):
    counts=Counter(st['pool'][i,x] for i,x in enumerate(a) if x!=2)
    return sum(v*(v-1)//2 for v in counts.values())/15,max(counts.values(),default=0),counts[0]/6
def trial(seed,arm,display,offset,g,tables):
    recorded={}
    def step(st):
        if st['t']!=6:
            return decide(st,rule(st,'R1'),'G1')
        cards=observe(st)
        keys=[(*c,(offset+(i if display=='spread' else 0))%3) for i,c in enumerate(cards)]
        ranks=ranking(st,arm,keys,tables)
        a,meta=decide(st,ranks,g)
        pre,peak,p=concentration(st,ranks[:,0])
        post,peak2,p2=concentration(st,a)
        recorded.update(pre=pre,post=post,peak=peak,peak2=peak2,p=p,p2=p2,changes=meta['overrides'],
            requests=sum(int(j!=2) for j in ranks[:,0]),leases=sum(int(j!=2) for j in a),
            cards=' '.join(keyname(k) for k in keys),ranks=' '.join(''.join(map(str,v)) for v in ranks),
            actions=''.join(map(str,a)))
        return a,meta
    r=simulate(seed,step)
    return dict(seed=seed,arm=arm,display=display,offset=offset,gate=g,**recorded,Z=r['Z'],L=r['L'],ordinary=r['ordinary'])
def main(raw,out):
    table={m:read(raw,'loop',m) for m in MAIN}
    data=[];averaged=[]
    keys=['pre','post','peak','peak2','p','p2','changes','requests','leases','Z','L','ordinary']
    for seed in range(81000,81216):
        for m in (*MAIN,'MIX'):
            grid={}
            for g in ('G1','G2'):
                for disp in ('common','spread'):
                    arr=[trial(seed,m,disp,r,g,table) for r in range(3)]
                    grid[g,disp]=arr
                    data.extend(arr)
                    averaged.append(dict(seed=seed,arm=m,gate=g,display=disp,
                               **{k:mean(float(r[k]) for r in arr) for k in keys}))
                for i in range(6):
                    for k in ('cards','ranks'):
                        assert sorted(r[k].split()[i] for r in grid[g,'common'])==sorted(r[k].split()[i] for r in grid[g,'spread'])
            for disp in ('common','spread'):
                for a,b in zip(grid['G1',disp],grid['G2',disp]):
                    assert a['cards']==b['cards'] and a['ranks']==b['ranks']
    def contrast():
        groups=[s%3 for s in range(81000,81216)]
        for m in (*MAIN,'MIX'):
            for g in ('G1','G2'):
                for k in ('pre','post','peak','changes','Z','L','ordinary'):
                    def values(d):return [x[k] for x in averaged if x['arm']==m and x['gate']==g and x['display']==d]
                    dif=[x-y for x,y in zip(values('common'),values('spread'))]
                    yield paired(m+'-'+g+' common minus spread',k,dif,groups)
    write(out/'synchrony.csv',data);write(out/'synchrony_summary.csv',aggregate(averaged,['arm','gate','display'],keys))
    write(out/'synchrony_tests.csv',contrast())
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
