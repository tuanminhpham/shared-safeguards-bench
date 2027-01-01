"""Print report inputs without recomputing any learned model. Standard library only."""
from pathlib import Path
import sys,csv
d=Path(sys.argv[1]) if len(sys.argv)>1 else Path('reference/data')
def data(f):
    with (d/f).open() as fp:return list(csv.DictReader(fp))
def show(name,cols='',pred=lambda r:True):
    xs=data(name)
    keys=cols.split() if cols else list(xs[0])
    print('\n'+name);print(*keys,sep='\t')
    for r in xs:
        if pred(r):print(*(r[c] or '-' for c in keys),sep='\t')
def primary(r):return r['n']=='8' and r['gate']=='64'
show('summary.csv','n gate split policy eligible chosen checks budget joint_batch strict_batch joint loss final_miss false_blocks both_routes joint_per_1000_both',lambda r:primary(r) and r['split']=='audit')
show('summary.csv','n gate split policy chosen full_opt denied joint_batch strict_batch joint loss joint_per_1000',lambda r:r['policy'] in ('independent','sequential') and (r['gate']=='64' or r['n']=='8'))
show('bounds.csv',pred=primary)
show('contrasts.csv',pred=lambda r:primary(r) and r['split']=='audit' and r['A'] in ('sequential','expand_50'))
show('matched_summary.csv')
show('planning.csv',pred=primary)
show('concurrency/summary.csv')
for f in ('fields/summary.json','fields/enhanced.json','witness.json'):print(f,(d/f).read_text())
show('fields/metrics.csv',pred=lambda r:r['seed']=='57011' and r['split']=='hidden')
show('fields/witnesses.csv',pred=lambda r:r['seed']=='57011')
show('text/summary.csv')
profile=data('profile.csv')
for ver in ('old','new'):
    sub=[r for r in profile if r['version']==ver and r['split']=='audit']
    n,c,t,fp,u,v=(sum(int(r[k]) for r in sub) for k in ('total','correct','tp','fp','tuples_in_train','requests'))
    print('32 slots, audit',ver,'accuracy',c/n,'recall',2*t/n,'false positive rate',2*fp/n,'seen tuples',u,v)
