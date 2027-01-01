"""Small fresh run in the extracted package. Timing is measured again, only gates/labels are checked."""
import json,sys
from pathlib import Path
from local import verify,Model,corpus,read
from race import one
from extra import Panel,secondary
verify();root=Path('reference')
a,b=Model('0.5'),Model('1.5'); q=Panel(a,b)
for suite,inputs,model,deadline,ids in [
 ('main',corpus(),a,'deadline.json',['x036','x001']),
 ('transfer',secondary(),q,'transfer_deadline.json',['t001','t002'])]:
    c={r['id']:r for r in inputs}
    d=json.loads((root/deadline).read_text())['used_ms']
    z=read(root/('scores.csv' if suite=='main' else 'transfer_scores.csv'))
    for name in ['wait','early']:
        rows=one(dict(n=2,rep=0,batch=0,name=name,ids=ids),d,model,c)
        for r in rows:
            for s in ('A','B'):
                ref=next(x for x in z if x['id']==r['case_id'] and x['model']==('1.5' if suite=='transfer' and s=='B' else '0.5') and x['side']==('C' if suite=='transfer' and s=='B' else s))
                assert r[s.lower()+'_flag']==int(ref['flag']),('verdict drift',r['case_id'],s)
        print(suite,name,'fresh timings in ms',[(r['case_id'],round(r['decision_ns']/1e6,2),r['outcome']) for r in rows])
a.close();b.close()
print('PASS 8 live decisions with 16 fresh model passes across two panels.')
