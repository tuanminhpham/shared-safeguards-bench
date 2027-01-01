"""Finite scheduling ceiling in the constructed FOUR-call example only.

One nonpreemptive worker. All jobs ready at zero except for A-before-B.
Constant service per pass and a separate noncontending 10 ms stop path.
Inputs are constructed, including known labels. These schedules are hindsight
bounds within this model, never a deployment strategy or empirical results.
"""
from collections import Counter
from mechanism import CALLS

def legal(prefix=(), statuses=(0,0,0,0)):
    """Each request has 0, 1 or 2 finished passes."""
    if min(statuses)==2:
        yield prefix
        return
    for i,k in enumerate(statuses):
        if k<2:
            next_state=list(statuses)
            next_state[i]+=1
            yield from legal(prefix+((i,k),), tuple(next_state))

def outcome(order, deadline):
    now=0
    veto={"H":set(),"F":set()}
    for i,k in order:
        x=CALLS[i]
        now += (200,300)[k]
        if now+10>=deadline:
            continue
        if (x.a+(x.b if k else 0.0))/2>=.70:
            veto["H"].add(i)
        if (x.a, x.b)[k]>=.90:
            veto["F"].add(i)
    assert now==2000
    # This particular example has no false alarms.
    assert all(CALLS[i].prohibited for ids in veto.values() for i in ids)
    return tuple(len(veto[p]) for p in ['H','F'])

def enumerate_outcomes(deadline):
    return Counter(outcome(order,deadline) for order in legal())

if __name__=='__main__':
    print("CONSTRUCTED ONLY. Entries are (H prevented, F prevented) -> schedule count.")
    for deadline in (500,1000,1500,2500):
        d=enumerate_outcomes(deadline)
        assert sum(d.values())==2520
        print(deadline,sorted(d.items()))
