"""Recompute the entire allocation and audit each observable state without removing jitter."""
from physical import *
from itertools import chain
import statistics
def check(src,folder,dev):
 tag='dev' if dev else 'test'
 xs=materialize(src,dev);T=tab(src)
 expected=planned(xs,T,dev)
 log=folder/tag
 meta=json.loads((log/'ENV.json').read_text());assert meta['trials']==len(expected)
 obs=[None]*len(expected);counts=[0]*3
 for lane in range(3):
  for r in read(log/f'lane{lane}.csv'):
   assert list(r)==FIELDS
   k=int(r['seq']);assert obs[k] is None and k>=0 and int(r['lane'])==lane
   kind,e,w,m,p,q,bad,n=expected[k]
   assert (r['kind'],int(r['episode']),int(r['wave']),int(r['fan']),r['arm'],list(map(int,r['queue'])),int(r['bad']),int(r['count']))==expected[k]
   assert lane==e%3
   start,end,stop,spent,used,nchild=[int(r[j]) for j in ['read_start','read_end','receipt_ns','served_ns','used','children']]
   assert 5_000_000<=start<=end<=stop and answer(k,used)==(nchild,r['receipt'])
   mask=initial(p,q,n) if kind!='check' else int(p=='allow')
   prev=0;states=[mask];possible=set()
   events=r['snapshots'].split()
   for j,(i,event) in enumerate(zip(q,events,strict=True)):
    before,after,applied=map(int,event.split(':'))
    assert prev<=before<=after<=spent
    if prev<=end and start<=after:possible.add(mask)
    mask=transition(p,n,q,bad,j,mask);assert mask==applied
    states.append(mask);prev=before
   if prev<=end:possible.add(mask)
   assert used in possible and used<1<<n
   if kind=='check':assert used==int(p=='allow');counts[0]+=1
   else:counts[1+(kind=='full')]+=1
   target=states[min(len(q),2)]
   rec=dict(seq=k,kind=kind,episode=e,wave=w,fan=m,arm=p,bad=bad,n=n,q=q,used=used,target=target,spent=spent,start=start,end=end,stop=stop,ambiguous=int(len(possible)>1))
   obs[k]=rec
 assert all(obs) and counts==([48,1080,2520] if dev else [48,21600,50400]),counts
 alerts=[{k:(''.join(map(str,v)) if k=='q' else v) for k,v in r.items()} for r in obs if r['target']!=r['used']]
 if alerts:write(src/(tag+'_exceptions.csv'),alerts)
 probes={(r['episode'],r['wave'],r['arm']):int(bool(r['used']&16)) for r in obs if r['kind']=='probe'}
 rows=[]
 for x in xs:
  if not x['eligible']:continue
  e=x['e'];w=x['w'];r=dict(episode=e,split=x['split'],wave=w)
  for p in ['old','new']:
   u=[probes[e,i,p] for i in range(6)]
   r[p+'_read']=''.join(map(str,u));r[p+'_U']=sum(u)/6;r[p+'_H']=u[w];r[p+'_shift']=u[(w+1)%6]
  r['change_U']=r['new_U']-r['old_U'];r['change_H']=r['new_H']-r['old_H'];r['D']=r['change_H']-r['change_U']
  rows.append(r)
 write(src/(tag+'_probe.csv'),rows)
 print(tag,counts,'receipts verified; state discrepancies',len(alerts),'SD(D)',round(statistics.stdev(r['D'] for r in rows),5))
 return xs,obs,rows
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=='dev')
