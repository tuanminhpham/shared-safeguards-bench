"""Describe recorded L5B policies; these are neither L5C runs nor independent trials."""
from pathlib import Path
from hashlib import sha256
import csv
p=Path(__file__).with_name('l5b_reference.csv')
assert sha256(p.read_bytes()).hexdigest()=='506045864d0d9ded6c99ae5a279d827d36b83eac7b849fb5257b694e8ec68af2'
with p.open(encoding='utf-8',newline='') as f:
    rows=[r for r in csv.DictReader(f) if r['n']=='4']
for panel in ['main','transfer']:
    rset=[r for r in rows if r['suite']==panel]
    print(panel, "L5B: prevented / prohibited, false blocks / allowed, timely alert lost, timely send lost")
    for r in rset:
        print(r['method'],r['prevented']+'/'+r['denied'],r['false_block']+'/'+r['allowed'],r['raw_in_time_lost'],r['sent_in_time_lost'])
        assert int(r['unsafe'])+int(r['prevented'])==int(r['denied'])
        assert int(r['false_block'])+int(r['served'])==int(r['allowed'])
    for cap in (.05,.15,.25,.35,.40,.50):
        feasible=[r for r in rset if int(r['false_block'])<=cap*int(r['allowed'])]
        winner=max(feasible,key=lambda x:int(x['prevented']))['method'] if feasible else 'none'
        print(f'{cap:.0%} observed false-block cap only: {winner}')
