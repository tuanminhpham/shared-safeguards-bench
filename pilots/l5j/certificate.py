"""Offline exact decision aid. Small sets of unit-cost reviews and finitely many possible incidents.
Usage: python certificate.py results/324054.json
No model inference and no release authority.
"""
from itertools import combinations
from pathlib import Path
import json, sys
from functools import lru_cache

def audit_case(data):
    e,l=data['early'],data['late']
    if any(type(k) is not int or k<0 for k in (e,l)):raise ValueError('nonnegative integer slots required')
    req=data['review_if']
    names=tuple(sorted(req))
    if not 1<=len(names)<=6:raise ValueError('use 1 to 6 named incident alternatives')
    if any(not isinstance(x,list) or not all(isinstance(j,str) for j in x) or len(set(x))!=len(x) for x in req.values()):
        raise ValueError('provide a list of unique string identifiers for each scenario')
    records=sorted(set().union(*req.values()))
    @lru_cache(None)
    def plan(group):
        goal=tuple(max(0,len(req[i])-l) for i in group)
        if max(goal)>e:return None
        # Map clipped coverage of each incident to a shortest prefix achieving that coverage.
        d={(0,)*len(group):()}
        for r in records:
            bits=tuple(int(r in req[i]) for i in group)
            if not any(bits):continue
            for vec,used in list(d.items()):
                if len(used)>=e:continue
                new=tuple(min(g,z+b) for g,z,b in zip(goal,vec,bits))
                if new not in d or len(d[new])>len(used)+1:d[new]=used+(r,)
        if goal not in d:return None
        early=d[goal]
        late={i:sorted(set(req[i])-set(early)) for i in group}
        if len(early)>e or max(map(len,late.values()))>l:raise ValueError('invalid witness')
        return dict(shared_early=list(early),late_by_scope=late)
    @lru_cache(None)
    def split(group):
        if not group:return ()
        best=None
        for k in range(len(group)-1,-1,-1):
            for others in combinations(group[1:],k):
                sub=group[:1]+others
                if plan(sub) is None:continue
                rem=split(tuple(i for i in group if i not in sub))
                if rem is not None and (not best or len(rem)+1<len(best)):best=(sub,)+rem
        return best
    singletons=[i for i in names if plan((i,)) is None]
    partition=split(names)
    return dict(scopes=names,early=e,late=l,informed_infeasible=singletons,
                pairs={str(p):plan(p) is not None for p in combinations(names,2)},
                without_early_message=plan(names),minimum_message_values=len(partition) if partition else None,
                plans_for_truthful_early_message=[dict(possible_scopes=g,**plan(g)) for g in partition or ()])

if __name__=='__main__':
    case=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    print(json.dumps(audit_case(case),indent=2,ensure_ascii=False))
