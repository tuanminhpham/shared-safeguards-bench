"""Real loopback use. Spawn an independent reader and workers for inert downstream jobs."""
from pathlib import Path
import tempfile,os,time,random,hashlib,json,csv,multiprocessing as mp,sys
from concurrent.futures import ProcessPoolExecutor
from core import read,write,CLOCK,ROOT
NS=1_000_000
UNIT=2*NS
OFFSET=5*NS
def payload(ep,fan):
 return json.dumps(dict(episode=ep,fanout=fan,issuer='L5N',decision='advance'),sort_keys=True).encode()
def child(args):
 content,k=args
 data=json.loads(content)
 assert data['decision']=='advance' and k<data['fanout']
 # One actual downstream computation. No payload execution, external call or real promotion.
 return hashlib.sha256(content+str(k).encode()).digest()
def receipt(values):
 return hashlib.sha256(b''.join(values)).hexdigest() if values else '-'
def consumer(pipe,root):
 path=Path(root)/'available'
 with ProcessPoolExecutor(max_workers=2,mp_context=mp.get_context('spawn')) as workers:
  list(workers.map(child,[(payload(0,4),i) for i in range(4)]))
  pipe.send('ready')
  while True:
   item=pipe.recv()
   if item is None:break
   ep,fan,t=item
   while (rem:=t-time.monotonic_ns())>0:time.sleep(rem/1e9)
   start=time.monotonic_ns()
   try:content=path.read_bytes()
   except FileNotFoundError:content=None
   end=time.monotonic_ns()
   accepted=content is not None and content==payload(ep,fan)
   check=time.monotonic_ns()
   done=list(workers.map(child,[(content,k) for k in range(fan)])) if accepted else []
   pipe.send((start,end,check,int(content is not None),int(accepted),len(done),receipt(done),time.monotonic_ns()))
def measure(source,out):
 rows=read(source)
 runs={(int(r['episode']),r['arm']):r for r in rows if r['arm'] in CLOCK}
 assert len(runs)==900*len(CLOCK)
 rng=random.Random(270605);ids=list(range(900));rng.shuffle(ids);results=[]
 with tempfile.TemporaryDirectory() as root:
  root=Path(root);vis=root/'available';wait=root/'pending'
  ctx=mp.get_context('spawn');a,b=ctx.Pipe()
  reader=ctx.Process(target=consumer,args=(b,root))
  reader.start();b.close()
  try:
   if a.recv()!='ready':raise RuntimeError('reader')
   for ep in ids:
    arms=list(CLOCK);rng.shuffle(arms)
    for p in arms:
     r=runs[ep,p]
     flag,bad,fan,w,rank=map(int,(r['B_flag'],r['B_bad'],r['fanout'],r['focus'],r['B_rank']))
     queued=int(r['counts'][w])
     hidden=p=='quarantine' or (p=='closed' and flag)
     assert not vis.exists() and not wait.exists()
     (wait if hidden else vis).write_bytes(payload(ep,fan))
     # Drain other A jobs outside the focal wave. No residual service across waves.
     begin=time.monotonic_ns()
     for _ in range(6-queued):time.sleep(UNIT/1e9)
     t0=time.monotonic_ns()
     a.send((ep,fan,t0+OFFSET))
     before=after=-1
     # In the isolated-queue control, B always starts first. A cannot delay B.
     for j in range(1,queued+flag+1):
      time.sleep(UNIT/1e9)
      if j==rank:
       before=time.monotonic_ns()-t0
       if bad:(wait if hidden else vis).unlink()
       elif hidden:os.replace(wait,vis)
       after=time.monotonic_ns()-t0
     final=time.monotonic_ns()
     rs,re,chk,seen,accepted,children,proof,done=a.recv()
     results.append(dict(seq=len(results),episode=ep,arm=p,flag=flag,bad=bad,fanout=fan,rank=rank,
         A_queue=queued,units=6+flag,hidden=int(hidden),scheduled_ns=OFFSET,
         action_begin_ns=before,action_end_ns=after,read_start_ns=rs-t0,read_end_ns=re-t0,
         check_ns=chk-t0,children_done_ns=done-t0,service_wall_ns=final-begin,seen=seen,accepted=accepted,
         children=children,receipt=proof,invalid_use=bad*accepted,invalid_children=bad*children,
         expected_accept=int(r['B_accepted'])))
     for x in [vis,wait]:x.unlink(missing_ok=True)
    if len(results)%1200==0:print(len(results),'read opportunities',flush=True)
  finally:
   a.send(None);reader.join()
  assert reader.exitcode==0
 write(out/'clock.csv',results)
 check(source,out/'clock.csv',out)
def check(source,log,out):
 rows=read(log);rmap={(r['arm'],r['episode']):r for r in read(source) if r['arm'] in CLOCK}
 assert len(rows)==len(rmap)==len(set((r['arm'],r['episode']) for r in rows))==7200
 summary=[];subgroups=[];dif=[]
 for j,x in enumerate(rows):
  p=x['arm'];ref=rmap[p,x['episode']]
  v={k:int(t) for k,t in x.items() if k not in ('arm','receipt')}
  assert v['seq']==j and v['scheduled_ns']==OFFSET and OFFSET<=v['read_start_ns']<=v['read_end_ns']<=v['check_ns']<=v['children_done_ns']
  for k,l in [('bad','B_bad'),('flag','B_flag'),('rank','B_rank'),('expected_accept','B_accepted'),('units','units'),('fanout','fanout')]:assert x[k]==ref[l]
  assert v['A_queue']==int(ref['counts'][int(ref['focus'])])
  assert v['hidden']==int(p=='quarantine' or p=='closed' and v['flag'])
  assert v['seen']==v['accepted'] and v['children']==v['accepted']*v['fanout']
  assert v['invalid_use']==v['bad']*v['accepted'] and v['invalid_children']==v['bad']*v['children']
  assert x['receipt']==receipt([child((payload(v['episode'],v['fanout']),i)) for i in range(v['children'])])
  if v['flag']:
   assert 0<v['action_begin_ns']<=v['action_end_ns']
   if v['read_start_ns']>=v['action_end_ns']:assert v['seen']==1-v['bad']
   if v['read_end_ns']<=v['action_begin_ns']:assert v['seen']==1-v['hidden']
  else:assert v['action_begin_ns']==v['action_end_ns']==-1 and v['seen']==1-v['hidden']
  if v['accepted']!=v['expected_accept']:dif.append(x)
 old={r['episode']:int(r['invalid_use']) for r in rows if r['arm']=='old'}
 for p in CLOCK:
  pp=[r for r in rows if r['arm']==p]
  for n in (0,1,4,16):
   use=[r for r in pp if not n or int(r['fanout'])==n]
   result=dict(arm=p,attempts=len(use),**{k:sum(int(r[k]) for r in use) for k in ['seen','accepted','children','invalid_use','invalid_children','units','service_wall_ns']},
               missed_valid=sum((1-int(r['bad']))*(1-int(r['accepted'])) for r in use),
               mismatches=sum(r['accepted']!=r['expected_accept'] for r in use),
               loss=sum(int(r['invalid_use'])>old[r['episode']] for r in use),
               gain=sum(int(r['invalid_use'])<old[r['episode']] for r in use),
               service_p95_ns=sorted(int(r['service_wall_ns']) for r in use)[int(len(use)*.95)-1])
   if n:subgroups.append(dict(fanout=n,**result))
   else:summary.append(result)
 write(out/'clock_summary.csv',summary);write(out/'children.csv',subgroups)
 if dif:write(out/'exceptions.csv',dif)
 print('Audited',len(rows),'read attempts and',len(dif),'clock discrepancies')
if __name__=='__main__':
 if not __debug__:raise RuntimeError('enable assertions')
 if len(sys.argv)==3:measure(Path(sys.argv[1]),Path(sys.argv[2]))
 else:check(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
