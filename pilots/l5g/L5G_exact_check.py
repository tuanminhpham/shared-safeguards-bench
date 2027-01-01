"""Exact synthetic counterexamples for Pilot L5G. Standard library only.
Run: python3 L5G_exact_check.py
No LLM, measured event frequencies, or operational systems are involved.
All output counts refer to synthetic service requests.
"""
from fractions import Fraction as F
from itertools import product
from math import comb

PLANS = {"A": (2, 1, 10), "B": (1, 2, 9)}
PAIRS = ["".join(x) for x in product("AB", repeat=2)]

def run(pair, shock=True, aid=True, floor=6, extra=0):
    """Two initial organizations, urgent queue, then a donor queue.
    Both leases persist through the urgent arrivals. Their emergency
    reserve can be fully used by urgent work. Extra capacity is per resource.
    """
    assert pair in PAIRS and 0 <= floor <= 8 and extra >= 0
    used_x, used_y, served_now = map(sum, zip(*(PLANS[a] for a in pair)))
    x, y = 5 + extra - used_x, 5 + extra - used_y
    assert min(x, y) >= 1
    urgent = 2 if shock else 0
    handled = min(x, y, urgent)
    assert min(x-handled, y-handled) >= 0
    waiting = (20-served_now) + 10*(urgent-handled)
    # Every pending request has one final chance at the donor site.
    transfers = min(waiting, 10-floor) if aid else 0
    own = min(8, 10-transfers)
    assert own >= floor and transfers + own <= 10
    missed = waiting-transfers + 8-own
    assert served_now+10*handled+transfers+own+missed == 20+10*urgent+8
    return dict(x=x, y=y, now=served_now, urgent=handled, pending=waiting,
                transferred=transfers, own_missed=8-own, missed=missed)

def law(p, rho):
    """Joint Bernoulli distribution. Equal marginals, independent at rho=0."""
    k = rho*p*(1-p)
    probs = [p*p+k, p*(1-p)-k, p*(1-p)-k, (1-p)**2+k]
    assert min(probs) >= 0 and sum(probs)==1
    assert probs[0]+probs[1]==probs[0]+probs[2]==p
    return dict(zip(PAIRS,probs))

def risk(p, rho, q=F(1)):
    """q is the exogenous probability of the balanced two-batch surge."""
    assert 0 <= q <= 1
    weights = law(p,rho)
    losses = F(0)
    events = F(0)
    for pair,w in weights.items():
        for shock,s in [(False,1-q),(True,q)]:
            out = run(pair,shock)
            losses += w*s*out["missed"]
            events += w*s*int(out["missed"]>0)
    assert losses == q*(8*p*p+10*(1-p)**2+18*rho*p*(1-p))
    assert events == q*(p*p+(1-p)**2+2*rho*p*(1-p))
    return losses,events

def majority(p,n):
    """Only for independent identical votes within one odd-sized committee."""
    assert n >= 1 and n % 2 == 1
    return sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(n//2+1,n+1))

def blind_test():
    """Separate extension. The event is inability to fit the full next batch.
    No transfer or service-loss claim is inferred from this event.
    """
    branches = [(1,3),(2,2),(3,1)]
    fail = {}
    for pair in PAIRS:
        r=run(pair)
        fail[pair] = tuple(int(x>r['x'] or y>r['y']) for x,y in branches)
    assert all(sum(v)==2 for v in fail.values())
    assert all(min(row[j] for row in fail.values())==0 for j in range(3))
    for prob in [(F(1,3),)*3, (F(4,5),F(1,10),F(1,10)), (F(1,10),F(4,5),F(1,10))]:
        regret = {pair:sum(a*b for a,b in zip(v,prob)) for pair,v in fail.items()}
        assert min(regret.values())==1-max(prob)
        print('branch probabilities',*[str(k) for k in prob], 'best blind failure',
              str(min(regret.values())), 'best pairs',
              ','.join(a for a,v in regret.items() if v==min(regret.values())))


def family_test():
    """Fixed notices and independent draws conditional on assigned families."""
    p1 = (F(3,5), F(4,5), F(1))
    mean = lambda v: sum(v, F(0))/len(v)
    def joint(u, v):
        # Enumerate choices, use the actual service simulation for each pair.
        return sum((u if pair[0]=="A" else 1-u)*(v if pair[1]=="A" else 1-v)
                   * run(pair)["missed"] for pair in PAIRS)
    for p2,expected in [(p1,F(12,25)), ((F(4,5),)*3,F(0)), (p1[::-1],-F(12,25))]:
        common = mean([joint(u,v) for u,v in zip(p1,p2)])
        independent = mean([joint(u,v) for u,v in product(p1,p2)])
        covariance = mean([u*v for u,v in zip(p1,p2)]) - mean(p1)*mean(p2)
        assert independent==F('5.52') and common-independent==18*covariance==expected
        print('shared vs independently drawn family',float(common),float(independent),
              'difference',float(common-independent))


def main():
    for a in PAIRS:
        print(a,run(a))
        assert run(a,False)['missed']==0
        assert run(a,extra=1)['missed']==0
        assert run(a,aid=False)['own_missed']==0
        assert run(a,floor=8)['own_missed']==0
        assert run(a,floor=8)['missed']==run(a)['missed']
    assert [run(a)['missed'] for a in PAIRS]==[8,0,0,10]
    assert [run(a)['own_missed'] for a in PAIRS]==[2,0,0,2]
    assert run('AA',aid=False)['missed']==10
    assert run('AA',floor=8)['missed']==8
    print('p  rho  expected_misses  probability_any_miss')
    for p,r,n in [(F(3,5),0,112),(F(4,5),0,138),(F(4,5),1,210)]:
        loss,event = risk(p,r)
        print(float(p),r,float(loss),float(event))
        assert loss==F(n,25)
    p3=majority(F(4,5),3)
    assert p3==F(112,125) and risk(p3,0)[0]==F("6.530688")
    print('3 independent votes per organization',float(p3),float(risk(p3,0)[0]))
    # These finite checks supplement the symbolic argument.
    for i,j,h in product(range(21),range(11),range(3)):
        risk(F(i,20),F(j,10),F(h,2))
    blind_test()
    family_test()
    print('PASS: exact enumeration, resource checks, conservation, controls and 693 parameter triples.')

if __name__ == "__main__":
    main()
