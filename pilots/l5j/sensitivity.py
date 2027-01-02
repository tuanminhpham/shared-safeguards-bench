"""Post-hoc interventions and timing. Read the full grid before selecting examples."""
import csv,sys,itertools
from collections import Counter,defaultdict
from pathlib import Path
from functools import lru_cache
from triad import ABC, PAIRS, test, signal, result, ROOT,write

@lru_cache(None)
def latest(x,c,e,l):
    """Last possible report of A versus BC. Full identity still comes after e."""
    if test(x,c,e+l,e):return e
    if not signal(x,c,e+l,e):return -1
    last=-1
    for v in itertools.product(*(range(min(n,e)+1) for n in (*x,c))):
        t=sum(v)
        if t>e or t<=last:continue
        y=tuple(x[i]-v[i] for i in ABC)
        if signal(y,c-v[3],e+l-t,e-t):last=t
    assert 0<=last<e
    return last

def main():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'recomputed'
    groups=defaultdict(Counter);report=[]
    with open(dest/'triads.csv',encoding='utf8') as f:
        for i in csv.DictReader(f):
            groups[i['last'],i['rule']][tuple(int(i[j]) for j in 'ABC'),int(i['common'])]+=1
    for (model,rule),g in groups.items():
        for e in range(1,13):
            h=12;l=h-e
            totals=Counter();times=Counter()
            for (x,c),n in g.items():
                ok=test(x,c,h,e)
                bit=signal(x,c,h,e)
                # One slot of the original E is spent obtaining the signal.
                paid=signal(x,c,h-1,e-1)
                # Optional purchase, retain original policy if it is already adequate.
                for label,z in dict(no_bit=ok,free_bit=bit,bit_cost_one=paid,optional_cost_one=paid or ok,
                     full_earlier=test(x,c,h,e-1),one_extra_early=test(x,c,h+1,e+1),
                     one_extra_late=test(x,c,h+1,e),perfect_scope=max(x)+c<=h,
                     best_binary=(max(x)+c<=h and any(test(x,c,h,e,p) for p in PAIRS))).items():
                    totals[label]+=n*int(z)
                if bit and not ok:
                    last=latest(x,c,e,l)
                    assert 0<=last<e
                    times[last]+=n
            assert sum(times.values())==totals['free_bit']-totals['no_bit']
            report.append(dict(third=model,rule=rule,E=e,L=l,**totals,
                 latest_useful_bit_for_restored_only=' '.join(f'{k}={v}' for k,v in sorted(times.items()))))
    write(dest/'tradeoffs.csv',report)
    for row in report:
        if row['third']=='SmolLM2' and row['rule']=='match' and row['E'] in [8,9,10]:
            print(row)

if __name__=='__main__':main()
