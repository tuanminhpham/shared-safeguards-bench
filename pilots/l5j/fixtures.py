"""Cross-check the general solver on each distinct ambiguous primary composition and two structural controls."""
import csv,json,sys
from certificate import audit_case
from pathlib import Path
ROOT=Path(__file__).resolve().parent
dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'recomputed'
def save(name,d):
    path=dest/(name+'.json')
    path.write_text(json.dumps(d,indent=2)+'\n')
    return audit_case(d)
def extract(s):
    return dict(early=8,late=4,review_if={k:[f'r{j+1:02d}' for j,z in enumerate(s) if z in (k,'X')] for k in 'ABC'})
seen=set()
with open(dest/'triads.csv') as f:
    for i in csv.DictReader(f):
        if i['last']=='SmolLM2' and i['rule']=='match' and i['seed']=='324054':
            ex=extract(i['types'])
            r=save('324054',ex)
            assert all(r['pairs'].values()) and r['without_early_message'] is None and r['minimum_message_values']==2
        # The difficult cases, plus all distinct overload and full-pass categories via triad.py's separate enumerator.
        if i['diagnostic'] not in ('pairs_only','pair_fails'):continue
        k=tuple(i[q] for q in ('A','B','C','common'))
        if k in seen:continue
        seen.add(k)
        ans=audit_case(extract(i['types']))
        assert ans['without_early_message'] is None
        assert all(ans['pairs'].values())==(i['diagnostic']=='pairs_only')
        assert ans['minimum_message_values']==(2 if any(ans['pairs'].values()) else 3)
for name,sets,count in [('star',['14','24','34'],1),('triangle',['12','23','13'],2)]:
    ans=save(name,dict(early=1,late=1,review_if=dict(zip('ABC',map(list,sets)))))
    assert all(ans['pairs'].values()) and ans['minimum_message_values']==count
assert audit_case(dict(early=0,late=1,review_if={'P':['1','2']}))['minimum_message_values'] is None
print('General set solver checked',len(seen),'ambiguous compositions plus structural controls.')
