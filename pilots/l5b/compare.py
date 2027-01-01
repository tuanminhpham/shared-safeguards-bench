"""Track verdict and latency drift on fresh runs. Do not require clock equality."""
from pathlib import Path
import csv,sys
from local import read
a,b=map(Path,sys.argv[1:])
for f in ('cases.csv','transfer_cases.csv','schedule.json','alone_schedule.json','transfer_schedule.json'):
    assert (a/f).read_bytes()==(b/f).read_bytes(),f
for f in ('scores.csv','transfer_scores.csv'):
    def margins(d):return {(r['id'],r['model'],r['side']):float(r['margin']) for r in read(d/f)}
    x,y=margins(a),margins(b);assert x.keys()==y.keys()
    print(f,len(x),'diff_flags',sum((x[i]>=0)!=(y[i]>=0) for i in x),'max_abs_d_margin',max(abs(x[i]-y[i])for i in x))
for f in ('timed.csv','alone_timed.csv','transfer_timed.csv'):
    s,t=read(a/f),read(b/f);assert len(s)==len(t)
    for u,v in zip(s,t):
        assert all(u[k]==v[k] for k in ('n','rep','batch','method','position','case_id','deny'))
    print(f,len(s),'changed commitment outcomes',sum(u['marker_seen']!=v['marker_seen'] for u,v in zip(s,t)),
          'changed OR verdicts',sum(u['flagged']!=v['flagged'] for u,v in zip(s,t)))
print('panel load method reference-to-rerun: unsafe served early_alert_escaped median_review_ms')
for s,t in zip(read(a/'analysis/timing_summary.csv'),read(b/'analysis/timing_summary.csv')):
    print(s['suite'],s['n'],s['method'],*(s[k]+'->'+t[k] for k in ['unsafe','served','raw_in_time_lost','inference_p50_ms']))
