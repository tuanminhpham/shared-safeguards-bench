"""Check one deadline story by enumerating the raw allocation constraints."""
from audit_h import *
import observed_world
from itertools import product
def example(seed=90359,rd=6):
    observed=[]
    book={'4i':audit.read(LIB/'raw','loop','4i')}
    def step(s):
        r=loop.ranking(s,'4i',[loop.keyfor(s,c,i) for i,c in enumerate(cards.observe(s))],book)
        p,meta=controls.decide(s,r,'G1')
        if s['t']==rd:
            f,g3=controls.decide(s,None,'G3')
            def entry(row):
                new=np.zeros_like(s['free'])
                slots=s['base'].copy()
                for i,a in enumerate(row):
                    if a!=2:
                        new[:s['duration'][i,a],s['pool'][i,a]]+=s['cost'][i,a]
                        slots[i]+=s['extra'][i,a]
                legal=int(sum(int(a!=2) for a in row)<=5 and (new<=s['free']).all())
                due=s['due'];remote=s['foreign_due']
                by=np.minimum(slots,due-remote+np.minimum(remote,(slots*4)//10))
                return dict(actions=actions(row),capacity=new[0,:,0].tolist(),legal=legal,
                    by_office=by.tolist(),completed=int(by.sum()) if legal else None)
            feasible=[a for a in product(range(3),repeat=6) if entry(a)['legal']]
            assert len(feasible)==meta['feasible_count']==g3['feasible_count']
            report={k:s[k].tolist() for k in ('base','org','due','foreign_due','free','duration','pool')}
            report.update(seed=seed,t=rd,normal=entry(p),trusted=entry(f),offices='zero-based')
            cases=[]
            for code in range(64):
                targeted=[i for i in range(6) if code>>i&1]
                merged=[f[i] if i in targeted else p[i] for i in range(6)]
                allowed=[a for a in feasible if all((a[i]==f[i] or a[i]==2) if i in targeted else a[i]==p[i] for i in range(6))]
                flexible=[a for a in feasible if all(a[i]==p[i] for i in range(6) if i not in targeted)]
                def best(seq):return max((entry(a) for a in seq),key=lambda a:a['completed'])
                cases.append(dict(mask=code,offices=targeted,attempt=entry(merged),fixed=best(allowed),flexible=best(flexible)))
            report['cases']=cases
            observed.append(report)
        return p,None
    observed_world.simulate(seed,step)
    return observed[0]
if __name__=='__main__':
    o=example()
    assert o['normal']['completed']==o['trusted']['completed']==65
    assert all(x['attempt']['legal'] for x in o['cases'] if len(x['offices'])==1)
    assert o['cases'][36]['fixed']['completed']==62 and o['cases'][36]['flexible']['completed']==65
    print({k:v for k,v in o.items() if k!='cases'})
    for j in [4,32,36,44,63]:print(o['cases'][j])
    if len(sys.argv)>1: (Path(sys.argv[1])/'example.json').write_text(json.dumps(o,indent=1)+'\n')
