"""Two eight-drill catalogues with exactly matched exposures up to order three."""
from itertools import combinations,product
from collections import Counter
def masks(k):
    yield from combinations(range(8),k)
def demand(S,stay=()):
    # Each non-AI fallback normally swaps pools. A chosen exception can
    # continue receiving service in the same pool under independent control.
    x=sum((i%2==0)^(i in S and i not in stay) for i in range(8))
    return x,8-x
def fail(S,stay=()):
    return min(int(max(demand(S,chosen))>7) for k in range(len(stay)+1) for chosen in combinations(stay,k))
def catalogue(parity):
    return [tuple(2*i+b for i,b in enumerate(bits)) for bits in product([0,1],repeat=4)
            if sum(bits)%2==parity]
def main():
    A,B=map(catalogue,[0,1])
    degree=[sum(fail(s) for s in masks(k)) for k in range(9)]
    assert degree==[0,0,0,0,2,0,0,0,0]
    for k in [1,2,3]:
        for obs in masks(k):
            def signature(cat):
                return Counter(tuple(i in s for i in obs) for s in cat)
            assert signature(A)==signature(B)
    assert [sum(map(fail,c)) for c in [A,B]]==[2,0]
    def bad(stay):
        return sum(fail(s,stay) for j in range(9) for s in masks(j))
    assert min(bad(s) for s in masks(1))==1
    assert bad([0,1])==0 and bad([0,2])==1
    print('Conflicts in all 256 subsets by size',degree)
    print('Even catalogue',[(s,demand(s),fail(s)) for s in A])
    print('Odd catalogue',[(s,demand(s),fail(s)) for s in B])
    print('Matched 8 single, 28 pair and 56 triple laws. Rates 2/8 and 0/8.')
    print('With two preauthorized exceptions: opposite directions 0/256, same direction 1/256.')
if __name__=='__main__':main()
