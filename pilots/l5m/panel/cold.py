"""Post hoc computational check. Rerun seven fixed prompts per model without prefix reuse."""
import sys,os,csv,json,hashlib,gc
from pathlib import Path
from cases import *
def main(weights,out,name):
 import llama_cpp as lc
 assert __debug__ and not (out/(name+'.csv')).exists()
 weight=weights/(name+'.gguf')
 sha=digest(weight)
 assert sha==next(r[-1] for r in csv.reader((ROOT/'MODELS.tsv').read_text().splitlines(),delimiter='\t') if r[0]==name)
 # This check intentionally uses one thread to test a different batch layout.
 m=lc.Llama(model_path=str(weight),seed=270501,verbose=False,n_ctx=512,n_batch=512,n_ubatch=512,n_threads=1,n_threads_batch=1,n_gpu_layers=0,logits_all=False)
 data=[]
 for v,i,status,n in trials():
  if (i,status) not in [(10,'below'),(2,'clean'),(2,'changed'),(3,'blind')]:continue
  if (i==2 and v not in (0,1)) or (i==3 and v!=2) or (i==10 and v==0):continue
  prompt=render(name,question(v,i,status,n))
  def tok(t):return m.tokenize(t.encode(),add_bos=name=='Phi',special=True)
  ids=tok(prompt); choices='HP' if v==2 else 'AB'
  assert all(tok(prompt+s)[:-1]==ids for s in choices)
  tokens=[tok(prompt+s)[-1] for s in choices]
  m.reset();m.eval(ids)
  g=m._ctx.get_logits();x,y=[float(g[k]) for k in tokens]
  assert np.isfinite([x,y]).all()
  data.append(dict(model=name,format=v,case=i,view=status,prompt=hashlib.sha256(prompt.encode()).hexdigest(),left=x,right=y,approve=decode(v,int(y>x))))
 assert len(data)==7
 write(out/(name+'.csv'),data)
 m.close()
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
