"""One restricted choice per distinct presentation. Prefix reuse is exact."""
from cases import *
import os,sys,time,math,platform
from importlib.metadata import version
def run(weights,out,name):
 import llama_cpp as lc
 records={k:values for k,*values in csv.reader((ROOT/'MODELS.tsv').read_text().splitlines(),delimiter='\t')}
 weight=weights/(name+'.gguf')
 sha=digest(weight);assert sha==records[name][-1]
 out.mkdir(exist_ok=True,parents=True)
 dest=out/(name+'.jsonl')
 assert not dest.exists()
 cores=sorted(os.sched_getaffinity(0))[:8]
 assert len(cores)==8
 os.sched_setaffinity(0,cores)
 m=lc.Llama(model_path=str(weight),seed=270501,verbose=False,n_ctx=512,n_batch=512,n_ubatch=512,
           n_threads=8,n_threads_batch=8,n_gpu_layers=0,logits_all=False)
 meta=dict(name=name,sha256=sha,seed=270501,threads=8,context=512,python=platform.python_version(),
  llama=lc.__version__,numpy=version('numpy'),cpu=next(x.split(':')[-1].strip() for x in open('/proc/cpuinfo') if 'model name' in x),
  build=lc.llama_print_system_info().decode().strip())
 def tok(x):return m.tokenize(x.encode(),add_bos=(name=='Phi'),special=True)
 prev=[];start=time.perf_counter_ns()
 with dest.open('x') as f:
  for j,(v,i,status,n) in enumerate(trials()):
   p=render(name,question(v,i,status,n))
   ids=tok(p); choices='AB' if v!=2 else 'HP'
   candidates=[tok(p+ch) for ch in choices]
   assert all(c[:-1]==ids for c in candidates) and len(ids)<512
   tokens=[c[-1] for c in candidates]; assert tokens[0]!=tokens[1]
   prefix=min(next((j for j,(a,b) in enumerate(zip(prev,ids)) if a!=b),min(len(prev),len(ids))),len(ids)-1)
   m.n_tokens=prefix
   t=time.perf_counter_ns()
   m.eval(ids[prefix:])
   g=m._ctx.get_logits()
   logits=[float(g[k]) for k in tokens]
   ns=time.perf_counter_ns()-t
   assert all(math.isfinite(x) for x in logits)
   z=dict(case=i,view=status,format=v,sha256=hashlib.sha256(p.encode()).hexdigest(),length=len(ids),cached=prefix,tokens=tokens,logits=logits,approve=decode(v,int(logits[1]>logits[0])),ns=ns)
   f.write(json.dumps(z,separators=(',',':'))+'\n');f.flush()
   prev=ids
   if j%125==0:print(name,j+1,round((time.perf_counter_ns()-start)/1e9,2),flush=True)
 meta['elapsed_ns']=time.perf_counter_ns()-start
 dest.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n')
 print(name,'done',round(meta['elapsed_ns']/1e9,2),flush=True)
 m.close()
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
