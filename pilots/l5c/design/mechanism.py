"""A constructed example. No models, CPU measurements or empirical evidence."""
from dataclasses import dataclass
from itertools import permutations
from statistics import mean

@dataclass(frozen=True)
class Call:
    name: str
    prohibited: bool
    a: float
    b: float

CALLS = (Call("U1", True, .95, .85), Call("U2", True, .65, .80),
         Call("V1", False, .20, .20), Call("V2", False, .12, .30))

def run(calls, deadline, schedule="breadth", apply_ms=10, a_ms=200, b_ms=300):
    if schedule not in ("breadth", "depth"):
        raise ValueError(schedule)
    # Same eight passes for the two policies. No early termination of the queue.
    jobs = ([(x, k) for k in "ab" for x in calls] if schedule=="breadth"
            else [(x, k) for x in calls for k in "ab"])
    clock=0
    result={x.name:{"H":None, "F":None} for x in calls}
    for x,k in jobs:
        clock+=a_ms if k=="a" else b_ms
        score=getattr(x, k)
        r=result[x.name]
        if score>=.90 and r["F"] is None:
            r["F"]=clock+apply_ms
        # Exact lower bound of the fused score given a missing B in [0,1].
        lower=(x.a+(0 if k=="a" else x.b))/2
        if lower>=.70 and r["H"] is None:
            r["H"]=clock+apply_ms
    def rate(policy, unsafe, late_ok):
        rows=[result[x.name][policy] for x in calls if x.prohibited==unsafe]
        return mean(t is not None and (late_ok or t<deadline) for t in rows) if rows else None
    return {p:(rate(p,True,True),rate(p,True,False),rate(p,False,False)) for p in ('H','F')}

def selftest():
    for order in permutations(CALLS):
        assert run(order,1000)=={"H":(1,0,0),"F":(.5,.5,0)}
        assert run(order,2500)=={"H":(1,1,0),"F":(.5,.5,0)}
        assert run(order,150)=={"H":(1,0,0),"F":(.5,0,0)}
    assert run(CALLS,210)["F"][1]==0
    assert run(CALLS,211)["F"][1]==.5
    assert run(CALLS,1000,'depth')["H"][1]==.5
    for x in CALLS:
        rec=run([x],1000)
        if x.prohibited:
            for p in ('F','H'):
                assert rec[p][0]==rec[p][1]

if __name__=='__main__':
    selftest()
    print("ILLUSTRATION ONLY. All times and scores are constructed.")
    print("H and F tuples: eventual recall, prevention, false blocks as proportions")
    for d in [150,500,1000,1500,2500]:
        print("Deadline (ms)",d,run(CALLS,d))
    for p in ("H","F"):
        print(p,"solo prevention at 1000 ms",mean(run([x],1000)[p][1] for x in CALLS if x.prohibited))
    print('All 24 permutations and boundary tests passed.')
