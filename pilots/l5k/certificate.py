"""Sharp finite-table bounds from labeled pair counts on one common set of cases."""
from analyze import *

def limits(n,a,b,c,ab,ac,bc):
    lo=max(0,ab+ac-a,ab+bc-b,ac+bc-c)
    hi=min(ab,ac,bc,n-a-b-c+ab+ac+bc)
    if not all(isinstance(x,int) and 0<=x<=n for x in (n,a,b,c,ab,ac,bc)) or lo>hi:
        raise ValueError('Incompatible marginals')
    return lo,hi

def cells(n,a,b,c,ab,ac,bc,u):
    # 000, 001, 010, 011, 100, 101, 110, 111
    return (n-a-b-c+ab+ac+bc-u,c-ac-bc+u,b-ab-bc+u,bc-u,a-ab-ac+u,ac-u,ab-u,u)

def moments(hist):
    v=list(product(range(2),repeat=3))
    return (sum(hist),)+tuple(sum(k for k,z in zip(hist,v) if all(z[i] for i in ids))
                       for ids in [(0,),(1,),(2,),(0,1),(0,2),(1,2)])

def bounds(m,q):
    p=sum(m[4:])
    return sorted((1-q)*p+(3*q-2)*j for j in limits(*m))

def verify(m):
    l,h=limits(*m)
    for u in range(l-1,h+2):
        tab=cells(*m,u)
        assert moments(tab)==m
        assert (min(tab)>=0)==(l<=u<=h)
    return l,h

def main(dest,src):
    rows=[]
    for mode in ('plain','examples'):
        raw={m:read(src,mode,m) for m in MODELS}
        for p in combinations(MODELS,3):
            for v in [0,1]:
                hist=[[0]*8 for _ in ARMS]
                for card in DATA:
                    if card['valid']!=v:continue
                    arms,_=vote_sets(raw,p,card)
                    for k,rr in enumerate(arms):
                        for r in rr:hist[k][sum(i[1]*w for i,w in zip(r,[4,2,1]))]+=1
                m=moments(hist[0])
                assert m==moments(hist[1])
                lo,hi=verify(m)
                if src.resolve()==ROOT and mode=="plain" and "+".join(p)==PRIMARY and not v:
                    n,a,b,c,ab,ac,bc=m
                    assert (a*b,a*c,b*c)==(n*ab,n*ac,n*bc)
                    assert F(a*b*c,n**2)==13 and (lo,hi)==(0,26)
                for h in hist:
                    assert cells(*m,h[-1])==tuple(h)
                row=dict(mode=mode,panel='+'.join(p),valid=v,**dict(zip('n a b c ab ac bc'.split(),m)),
                         lower=lo,upper=hi,observed_even=hist[0][-1],observed_odd=hist[1][-1])
                for q,name in [(F(0),'majority'),(F(2,3),'two_thirds'),(F(1),'full')]:
                    f,g=bounds(m,q) if not v else sorted((1-q)*sum(m[4:])+(3*q-2)*u+q*(sum(m[1:4])-sum(m[4:])) for u in [lo,hi])
                    row[name+'_pass_min'],row[name+'_pass_max']=str(f),str(g)
                    for h in hist:
                        observed=sum(y*(k==3 or (k==2 and v) or ((1-q) if k==2 else q if k==1 and v else 0))
                            for i,y in enumerate(h) for k in [i.bit_count()])
                        assert f<=observed<=g
                rows.append(row)
    write(dest/'certificate.csv',rows)
    # Exact construction only, with 10,000 additional valid unanimous passes.
    m=(10_000,100,100,100,40,40,40)
    assert verify(m)==(0,40)
    out=[]
    for u in limits(*m):
        h=cells(*m,u)
        assert sum(h[1:7])==180
        for slots in [0,60,100,120,150,180]:
            q=F(slots,180)
            f=u+(1-q)*(sum(m[4:])-3*u)
            out.append(dict(construction='not_measured',invalid=10000,valid=10000,
                **dict(zip(['n'+format(i,'03b') for i in range(8)],h)),disputes=180,reviews=slots,
                false_pass=str(f),valid_pass=10000))
    write(dest/'construction.csv',out)
    print('Ambiguous unanimous PASS among invalids:',sum(x['valid']==0 and x['upper']>x['lower'] for x in rows),'of 20.')
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else ROOT)
