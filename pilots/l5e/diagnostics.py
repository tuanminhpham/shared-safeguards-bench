"""Outcome-only diagnostics. These functions do not select admissions for any online policy."""
from itertools import combinations
from observations import MODELS,TRUTH
from network import cases,excess,CAP,total
from packets import simulate
def smallest(ids,loads,b):
    for size in range(1,len(ids)+1):
        for comb in combinations(ids,size):
            if excess(b,[loads[j] for j in comb])>0:return comb
    return ()
def pure(acts):
    for m in MODELS:
        for start,b,l,v in cases(acts[m]):
            ids=[j for j in range(6) if acts[m][start+j]==TRUTH[start+j]]
            cut=smallest(ids,l,b)
            assert not cut or len(cut)>=3
            used=[l[j] for j in ids]
            r=simulate(CAP,(30,)*3,used,'shuffle',57100+start)
            yield dict(actor=m,start=start,correct=len(ids),all_correct=int(len(ids)==6),correct_only_ids=' '.join(str(start+j) for j in ids),
                  correct_only_load=' '.join(map(str,total(used))),correct_only_breach=int(bool(cut)),correct_only_late=r['protected_late'],
                  witness_size=len(cut),minimal_witness=' '.join(str(start+j) for j in cut),
                  witness_load=' '.join(map(str,total([l[j]for j in cut]))))
def stale(acts):
    # A sensitivity experiment, not a fitted distribution. All methods receive the
    # same pre-event message and the same public envelope [30,34] on every link.
    from solvers import solve
    for m in MODELS:
        for start,b,l,v in cases(acts[m]):
            for p in ['fifo','strong','dp']:
                for reserve in (0,4):
                    approved=solve(p,tuple(d-reserve for d in b),l,v)
                    used=[l[j] for j in approved]
                    for shock in (0,2,4,6):
                        d=(30+shock,)*3
                        r=simulate(CAP,d,used,'shuffle',57100+start)
                        breach=int(excess((18-shock,)*3,used)>0)
                        if shock<=reserve:assert not breach
                        yield dict(actor=m,start=start,policy=p,reserve=reserve,shock=shock,breach=breach,admitted=len(approved),value=sum(v[j] for j in approved),shuffle_late=r['protected_late'],protected=r['protected_sent'])
