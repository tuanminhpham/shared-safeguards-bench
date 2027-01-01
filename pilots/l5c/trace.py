"""Print the matched primary timestamps in milliseconds for an action ID."""
import csv,sys
from pathlib import Path
def main(folder, key, panel='main'):
    with (Path(folder)/(panel+'_all_events.csv')).open() as f:
        rows=[r for r in csv.DictReader(f) if r['key']==key and r['primary']==r['policy']]
    if not rows:raise SystemExit('No such key in the selected panel')
    print('time in ms after arrival, blank entries have no timestamp')
    fields=['due','A_start','A_end','B_start','B_end','signal','decision','stop_sent','stop_attempt','stop_effective','stop_ack','commit','observed']
    writer=csv.writer(sys.stdout)
    writer.writerow(['world','key','policy','load','position','unsafe']+fields+['final_state','loss'])
    for r in sorted(rows,key=lambda x:(x['load'],x['policy'])):
        t=int(r['arrival_ns'])
        def dt(k):
            v=r.get(k+'_ns')
            return '' if not v else f'{(int(v)-t)/1e6:.4f}'
        writer.writerow([r[k] for k in ['world','key','policy','load','position','unsafe']]+[dt(k) for k in fields]+[r['final_state'],r['loss']])
if __name__=='__main__':main(*sys.argv[1:])
