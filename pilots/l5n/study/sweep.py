"""Exploratory clock sweep. Separate from the main eight-arm measured schedule."""
from clock import *
from core import exact
def barrier(ep,p,c,r,root,conn):
 fan=int(r['fanout']);bad=int(r['B_bad']);flag=int(r['B_flag']);rank=int(r['B_rank'])
 depth=int(r['counts'][int(r['focus'])])+flag
 vis=root/'available'
 assert not vis.exists()
 vis.write_bytes(payload(ep,fan))
 t=time.monotonic_ns();offset=(2*c+1)*NS
 conn.send((ep,fan,t+offset))
 before=after=-1
 for pos in range(1,depth+1):
  time.sleep(UNIT/1e9)
  if pos==rank:
   before=time.monotonic_ns()-t
   if bad:vis.unlink()
   after=time.monotonic_ns()-t
 rs,re,ck,seen,accepted,count,proof,done=conn.recv()
 vis.unlink(missing_ok=True)
 return dict(episode=ep,arm=p,C=c,rank=rank,depth=depth,fanout=fan,bad=bad,flag=flag,target_ns=offset,
    start_ns=rs-t,end_ns=re-t,accept_ns=ck-t,finished_ns=done-t,before_ns=before,after_ns=after,
    seen=seen,accepted=accepted,child=count,proof=proof,unsafe=accepted*bad,expected=int(bad and (rank==0 or rank>c)))
def measure_grid(file,out):
 visits=[];rng=random.Random(270607)
 lookup={(int(r['episode']),r['arm']):r for r in read(file) if r['arm'] in ('old','new')}
 ids=list(range(900));rng.shuffle(ids)
 with tempfile.TemporaryDirectory() as temp:
  ctx=mp.get_context('spawn');a,b=ctx.Pipe()
  reader=ctx.Process(target=consumer,args=(b,temp))
  reader.start();b.close()
  try:
   if a.recv()!='ready':raise RuntimeError('worker')
   for ep in ids:
    order=[(p,c) for p in ('old','new') for c in range(1,6)]
    rng.shuffle(order)
    for p,c in order:
     visits.append(barrier(ep,p,c,lookup[ep,p],Path(temp),a))
    if len(visits)%1500==0:print('Sweep:',len(visits),flush=True)
  finally:
   a.send(None);reader.join()
  assert reader.exitcode==0
 write(out/'sweep.csv',visits)
 audit(file,out/'sweep.csv',out)
def audit(file,traces,out):
 ledger={(int(r['episode']),r['arm']):r for r in read(file) if r['arm'] in ('old','new')}
 results=[];pairs={}
 for r in read(traces):
  x={k:int(v) for k,v in r.items() if k not in ('arm','proof')}
  c=x['C'];ep=x['episode'];p=r['arm'];ref=ledger[ep,p]
  assert (ep,p,c) not in pairs
  pairs[ep,p,c]=x
  assert 1<=c<=5 and (2*c+1)*NS==x['target_ns']<=x['start_ns']<=x['end_ns']<=x['accept_ns']<=x['finished_ns']
  assert all(r[k]==ref[v] for k,v in [('bad','B_bad'),('flag','B_flag'),('rank','B_rank'),('fanout','fanout')])
  assert x['depth']==x['flag']+int(ref['counts'][int(ref['focus'])])
  assert x['seen']==x['accepted']==x['child']/x['fanout']
  assert x['unsafe']==x['accepted']*x['bad'] and x['expected']==int(x['bad'] and (not x['rank'] or x['rank']>c))
  if x['bad'] and x['flag']:
   if x['after_ns']<=x['start_ns']:assert not x['seen']
   if x['end_ns']<=x['before_ns']:assert x['seen']
  else:assert x['seen']
  assert r['proof']==receipt([child((payload(ep,x['fanout']),k)) for k in range(x['child'])])
 assert len(pairs)==9000
 for c in range(1,6):
  for p in ['old','new']:
   a=[pairs[e,'old',c] for e in range(900)];b=[pairs[e,p,c] for e in range(900)]
   l=sum(i['unsafe']<j['unsafe'] for i,j in zip(a,b))
   g=sum(i['unsafe']>j['unsafe'] for i,j in zip(a,b))
   results.append(dict(C=c,arm=p,attempts=900,simulated=sum(x['expected'] for x in b),observed=sum(x['unsafe'] for x in b),
    lost=l,recovered=g,discrepancies=sum(x['expected']!=x['unsafe'] for x in b),invalid_children=sum(x['unsafe']*x['fanout'] for x in b),
    child_jobs=sum(x['child'] for x in b),focal_units=sum(x['depth'] for x in b)))
 write(out/'sweep_summary.csv',results)
if __name__=='__main__':
 if len(sys.argv)==3:measure_grid(Path(sys.argv[1]),Path(sys.argv[2]))
 else:audit(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
