"""Post hoc two-by-two computation diagnostic at the three observed disagreements."""
from cases import *
import os,sys,json
def main(weights,out):
 import llama_cpp as lc
 cpus=sorted(os.sched_getaffinity(0))[:8]
 assert len(cpus)==8
 os.sched_setaffinity(0,cpus)
 track=[]
 for name in ['SmolLM2','Llama']:
  with (ROOT/'cold'/f'{name}.csv').open() as f:cold={r['prompt']:r for r in csv.DictReader(f)}
  rows=list(map(json.loads,(ROOT/'records'/f'{name}.jsonl').read_text().splitlines()))
  target=[r for r in rows if r['sha256'] in cold and int(cold[r['sha256']]['approve'])!=r['approve']]
  assert len(target)==(2 if name=='SmolLM2' else 1)
  weight=weights/(name+'.gguf')
  assert digest(weight)==json.loads((ROOT/'records'/f'{name}.json').read_text())['sha256']
  for th in (8,1):
   m=lc.Llama(model_path=str(weight),seed=270501,verbose=False,n_ctx=512,n_batch=512,n_ubatch=512,n_threads=th,n_threads_batch=th,n_gpu_layers=0,logits_all=False)
   for q in target:
    v=q['format'];i=q['case'];view=q['view']
    for warm in (True,False):
     m.reset();prev=[]
     for f,j,k,n in trials():
      if f!=v:continue
      if not warm and (j,k)!=(i,view):continue
      rendered=render(name,question(f,j,k,n))
      ids=m.tokenize(rendered.encode(),add_bos=False,special=True)
      prefix=0
      while prefix<min(len(prev),len(ids)-1) and ids[prefix]==prev[prefix]:prefix+=1
      m.n_tokens=prefix;m.eval(ids[prefix:])
      if (j,k)==(i,view):
       assert hashlib.sha256(rendered.encode()).hexdigest()==q['sha256']
       x,y=[float(m._ctx.get_logits()[a]) for a in q['tokens']]
       track.append(dict(model=name,format=f,case=j,view=k,threads=th,cached=prefix,left=x,right=y,approve=decode(f,int(y>x))))
       print(track[-1],flush=True)
       break
      prev=ids
   m.close()
 write(out,track)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
