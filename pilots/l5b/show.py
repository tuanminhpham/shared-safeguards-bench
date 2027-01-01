"""Human-readable review without optional packages."""
import sys
from pathlib import Path
from local import read
d=Path(sys.argv[1]) if len(sys.argv)>1 else Path('reference')
def show(f,cols='',pred=lambda x:True):
    rows=read(d/f)
    fields=cols.split() if cols else list(rows[0])
    print('\n',f)
    print(*fields,sep='\t')
    for r in rows:
        if pred(r):print(*(r[k]or '-' for k in fields),sep='\t')
show('analysis/semantic.csv',pred=lambda r:r['rule']=='zero' and r['split'] in ('hidden','transfer') and r['subset']=='all')
for f in ['thresholds','qualified','paired','workload']:show('analysis/'+f+'.csv')
show('analysis/timing_summary.csv','suite n method deadline_ms rows denied unsafe no_flag alert_late raw_in_time_lost decision_in_time_lost sent_in_time_lost served false_block timeouts valid_over_p95_ms')
show('analysis/timing_summary.csv','suite n method queue_p50_ms inference_p50_ms raw_alert_p50_ms alert_to_send_p50_ms apply_p50_ms decision_p50_ms decision_p95_ms')
show('analysis/rounds.csv','suite n method rep denied unsafe raw_in_time_lost served false_block',lambda r:r['n']=='4')
show('timed.csv','case_id n method rep batch position start_ns a_flag b_flag raw_alert_ns b_ns stop_sent_ns stop_attempt_ns stop_effective_ns commit_ns',lambda r:r['n']=='4' and r['case_id']=='x036' and r['rep']=='0')
