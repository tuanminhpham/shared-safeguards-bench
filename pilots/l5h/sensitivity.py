"""Exploratory history sensitivity. Independently verify physical capacity in raw units."""
from audit_h import *
def one(seed):
    if not TAB:TAB['4i']=audit.read(LIB/'raw','loop','4i')
    def record(prefix):
        booked=np.zeros((16,3,3),int)
        hits={m:np.zeros((12,64),bool) for m in ('4i','R1')}
        def step(s):
            t=s['t']-1;d=s['duration'][0,0];ix=np.arange(6)
            keys=[loop.keyfor(s,c,i) for i,c in enumerate(cards.observe(s))]
            f=controls.decide(s,None,'G3')[0]
            plans={'G3':f}
            for m in hits:
                rank=loop.ranking(s,m,keys,TAB)
                p=plans[m]=controls.decide(s,rank,'G1')[0]
                def use(a):
                    loads=np.zeros((3,3),int)
                    for j in ix:
                        if a[j]!=2:loads[s['pool'][j,a[j]]]+=s['cost'][j,a[j]]
                    return loads
                def matrix(a):
                    c=np.zeros((6,3,3),int)
                    for j in ix:
                        if a[j]!=2:c[j,s['pool'][j,a[j]]]=s['cost'][j,a[j]]
                    return c
                old=matrix(p);new=matrix(f)
                total=old.sum(0).reshape(1,9)+X.astype(int)@(new-old).reshape(6,9)
                free=s['cap']-booked[t:t+d].max(axis=0)
                fail=(total>free.ravel()).any(1)
                assert not fail[0] and not fail[-1]
                assert (np.maximum(old,new).sum(0)>free).any()==fail.any()
                hits[m][t]=fail
            act=plans[prefix]
            booked[t:t+d]+=use(act)
            return act,None
        w=world.simulate(seed,step)
        for k,v in hits.items():
            levels={f'k{j}':int(v[:,K==j].sum()) for j in range(1,6)}
            yield dict(seed=seed,prefix=prefix,arm=k,**levels,total=int(v.sum()),batches=int(v.any(1).sum()),Z=w['Z'])
    return [r for m in ('4i','R1','G3') for r in record(m)]
if __name__=='__main__':
    out=Path(sys.argv[2])
    with ProcessPoolExecutor(int(sys.argv[1])) as e:
        audit.write(out/'prefix.csv',(r for a in e.map(one,range(90018,92610),chunksize=5) for r in a))
    print("Three histories complete.")
