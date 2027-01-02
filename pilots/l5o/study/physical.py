"""Isolated real-time gate. Each reader sees the published state only, never labels."""
from design import *
import os,tempfile,multiprocessing as mp
ns=time.monotonic_ns
FIELDS='seq lane kind episode wave fan arm queue bad count read_start read_end receipt_ns served_ns snapshots used children receipt'.split()
def expose(path,temp,k,mask):
 temp.write_text(f'{k} {mask}')
 os.replace(temp,path)
def initial(p,q,n):
 allbits=(1<<n)-1
 if p=='closed' and q:return 0
 return allbits-sum(1<<i for i in q) if p=='selective' else allbits
def transition(p,n,q,bad,j,mask):
 bit=1<<q[j]
 if p=='closed':return ((1<<n)-1)-(bad&sum(1<<i for i in q)) if j+1==len(q) else 0
 if bad&bit:return mask&~bit
 return mask|bit
def answer(k,mask):
 # A distinct inert computation for each enabled evidence ID in the child.
 out=[(k+1)*(i+7)**2 for i in range(8) if mask&(1<<i)]
 return len(out),hashlib.sha256(str((k,mask,out)).encode()).hexdigest() if out else '-'
def consume(conn,d,cpus):
 os.sched_setaffinity(0,{cpus[1]})
 path=Path(d)/'batch';receipt=Path(d)/'receipt'
 conn.send(True)
 while True:
  req=conn.recv()
  if req is None:break
  k,when=req
  while (delay:=when-ns())>0:time.sleep(delay/1e9)
  t=ns();raw=path.read_text();end=ns()
  key,mask=map(int,raw.split());assert key==k
  jobs,proof=answer(k,mask)
  if jobs:receipt.write_text(proof)
  conn.send((t,end,ns(),mask,jobs,proof))
def lane_worker(lane,cpus,queue,base):
 os.sched_setaffinity(0,{cpus[0]})
 ctx=mp.get_context('spawn')
 with tempfile.TemporaryDirectory() as d,(base/f'lane{lane}.csv').open('x') as f:
  wr=csv.writer(f,lineterminator='\n');wr.writerow(FIELDS)
  a,b=ctx.Pipe();worker=ctx.Process(target=consume,args=(b,d,cpus));worker.start();b.close();assert a.recv()
  path=Path(d)/'batch';temp=Path(d)/'tmp';receipt=Path(d)/'receipt'
  try:
   for k,job in queue:
    kind,e,w,m,p,q,bad,n=job
    mask=initial(p,q,n)
    if kind=='check':mask=int(p=='allow')
    expose(path,temp,k,mask)
    assert not receipt.exists()
    t0=ns();a.send((k,t0+5_000_000))
    if kind=='full':time.sleep(.0005)
    snaps=[]
    for j in range(len(q)):
     time.sleep(.002)
     mask=transition(p,n,q,bad,j,mask)
     before=ns()-t0;expose(path,temp,k,mask)
     snaps.append(f'{before}:{ns()-t0}:{mask}')
    spent=ns()-t0
    ts,te,td,used,nchild,proof=a.recv()
    assert 0<=used<(1<<n) and receipt.exists()==bool(used)
    if nchild:assert receipt.read_text()==proof;receipt.unlink()
    if kind=='check':assert used==mask
    wr.writerow([k,lane,kind,e,w,m,p,''.join(map(str,q)),bad,n,ts-t0,te-t0,td-t0,spent,' '.join(snaps),used,nchild,proof])
    if k%4500==0:print('done through',k,flush=True);f.flush()
  finally:a.send(None);worker.join()
  assert worker.exitcode==0
def planned(xs,T,dev):
 controls=[('check',i,0,1,p,[],0,1) for i in range(12) for p in ('allow','hold')]
 return controls+list(jobs(xs,T,dev))+controls
def run(src,dest,dev):
 cores=sorted(os.sched_getaffinity(0));assert len(cores)>=6
 base=dest/('dev' if dev else 'test');base.mkdir(exist_ok=False,parents=True)
 start=ns();xs=materialize(src,dev);T=tab(src)
 trials=list(enumerate(planned(xs,T,dev)))
 # Group all treatments on a root on one machine lane.
 ctx=mp.get_context('spawn');ps=[]
 for j in range(3):
  p=ctx.Process(target=lane_worker,args=(j,cores[j*2:j*2+2],[(k,x) for k,x in trials if x[1]%3==j],base))
  p.start();ps.append(p)
 for p in ps:p.join();assert p.exitcode==0
 meta=dict(trials=len(trials),cpu=cores[:6],seconds=(ns()-start)/1e9,python=sys.version.split()[0],timer='monotonic_ns',seed=270714+1000*int(dev))
 (base/'ENV.json').write_text(json.dumps(meta,indent=2)+'\n');print(meta,flush=True)
if __name__=='__main__':
 assert sys.argv[3] in ['test','dev']
 if not __debug__:raise RuntimeError('Assertions required')
 run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=='dev')
