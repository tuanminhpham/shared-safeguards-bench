"""Find assurance-only changes under two correct label rotations. Entire G1 trace stays fixed."""
from replay import prefix,score,cards,loss,ROOT,write
from itertools import product
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import sys,os,hashlib,json

def typ(x,y,p):
    return ('N' if y==p else 'A') if x==p else ('B' if y==p else 'C')
def one(seed):
    output=[]
    for mixed in [False,True]:
        panel='mix' if mixed else 'ref'
        data=prefix(seed,mixed)
        gain=[];drop=[];base=[];strict=[]
        for idx,(o,k,p) in enumerate(data):
            key=cards.keyname(k)
            x,y=(score(m)[key]['order'][0] for m in ('Phi','4i'))
            v=typ(x,y,p)
            base.append(v);strict.append(v if p in cards.good(k) else 'C')
            if p not in cards.good(k) or y not in cards.good(k):continue
            for r in [1,2]:
                kk=(*k[:4],(k[-1]+r)%3)
                w=score('4i')[cards.keyname(kk)]['order'][0]
                if w not in cards.good(kk) or (w==p)==(y==p):continue
                (gain if w==p else drop).append((idx,typ(x,w,p),o,key,cards.keyname(kk),x,y,w,p))
        for rule,ls in [('match',base),('rubric',strict)]:
            a,b,c,n=map(ls.count,'ABCN')
            m=max(a,b)+c;u=a+b+c
            kinds=set()
            for g,d in product(gain,drop):
                al=ls.copy()
                for i,z,*_ in (g,d): al[i]=z
                A,B,C,N=map(al.count,'ABCN')
                assert (a+c,b+c)==(A+C,B+C)
                ch=A+B+C-u
                if ch in kinds:continue
                kinds.add(ch)
                assert ch in [-1,0,1]
                output.append(dict(panel=panel,rule=rule,seed=seed,change=ch,burdenA=a+c,burdenB=b+c,
                       oldUnion=u,newUnion=u+ch,old=''.join(ls),new=''.join(al),gain=json.dumps(g),drop=json.dumps(d)))
    return output

def main():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    for name in ('INPUT.sha256','DISPLAY.sha256'):
        for line in (ROOT/name).read_text().splitlines():
            hexd,rel=line.split();assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==hexd
    dest=__import__('pathlib').Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'recomputed'
    dest.mkdir(exist_ok=True,parents=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=int(os.getenv('J_WORKERS','3'))) as pool:
        for rr in pool.map(one,range(108000,110592),chunksize=36):rows+=rr
    print('Candidates (at most one per direction per seed):',Counter((i['panel'],i['rule'],i['change']) for i in rows))
    if rows:write(dest/'rotations.csv',rows)
    grids=[];summary=[]
    for panel,rule in product(['ref','mix'],['match','rubric']):
        rr=[i for i in rows if (i['panel'],i['rule'])==(panel,rule)]
        changed={i['seed'] for i in rr if i['change']}
        by=defaultdict(set)
        for h in range(25):
            for e in range(h+1):
                active=[i for i in rr if max(i['burdenA'],i['burdenB'])<=h and (i['oldUnion']<=2*h-e)!=(i['newUnion']<=2*h-e)]
                for i in active:
                    by['any'].add(i['seed'])
                    by[i['change']].add(i['seed'])
                    if e==h//2:by['half'].add(i['seed'])
                    if e==6 and h==12:by['12'].add(i['seed'])
                grids.append(dict(panel=panel,rule=rule,H=h,E=e,lost=sum(i['change']==1 for i in active),restored=sum(i['change']==-1 for i in active)))
        assert changed==by['any']
        summary.append(dict(panel=panel,rule=rule,seeds=2592,swappable=len({i['seed'] for i in rr}),
              changed=len(changed),lost=len(by[1]),restored=len(by[-1]),both=len(by[1]&by[-1]),any_half=len(by['half']),at12=len(by['12'])))
    write(dest/'rotation_summary.csv',summary);write(dest/'rotation_grid.csv',grids)
    print((dest/'rotation_summary.csv').read_text(),end='')
if __name__=='__main__':main()
