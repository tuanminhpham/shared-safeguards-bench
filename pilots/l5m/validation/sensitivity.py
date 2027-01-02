"""Compute the minimum number of within-split exchanges needed to change classification."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'panel'))
from cases import load,masks,configs,hits,write,FOCUS
def main(out):
 ds=load();cfg=configs(ds);res=masks(ds)['reserve'];y=np.stack([hits(ds,c) for c in cfg],axis=1)
 score=y.sum(0)-res.astype(float)@y.astype(float)
 focus=np.array([c in FOCUS for c in cfg])
 t=1392; orig=score>=t
 row=[]
 for side in ('up','down'):
  h=y if side=='up' else 2-y
  gap=t-score if side=='up' else score-t+1
  start=0;two=0;one=0;sorted_gains=[]
  for d in ds:
   end=start+len(d['winner']);u=h[start:end];r=res[:,start:end];start=end
   def incoming(j):return r.astype(float)@(u==j).astype(float)
   x1=incoming(1);x2=incoming(2)
   b0=(u==0).sum(0)-incoming(0);b1=(u==1).sum(0)-x1
   a=np.minimum(x2,b0);two+=a;one+=np.minimum(x2-a,b1)+np.minimum(x1,b0-a)
   k=int(r[0].sum())
   sorted_gains.append(np.stack([np.sort(u[q],axis=0)[::-1]-np.sort(u[~q],axis=0)[:k] for q in r[:8]]))
  gains=np.sort(np.concatenate(sorted_gains,axis=1),axis=1)[:,::-1]
  assert np.array_equal(two[:8],(gains==2).sum(1))
  assert np.array_equal(one[:8],(gains==1).sum(1))
  cost=np.where(gap<=2*two,np.ceil(gap/2),gap-two)
  cost=np.where((gap>0)&(gap<=2*two+one),cost,999)
  for k in [1,2,5,10,20,51,102]:
   for tag,idx in [('all',np.ones(len(cfg),bool)),('other',~focus)]:
    count=(cost[:,idx]<=k);eligible=int(np.sum(gap[:,idx]>0))
    assert np.array_equal(count[:8],((np.maximum(gains[:,:k],0).sum(1)>=gap[:8])&(gap[:8]>0))[:,idx])
    row.append(dict(side=side,group=tag,budget=k,initially_eligible=eligible,can_cross=int(count.sum()),pct=f'{100*count.sum()/eligible:.6f}',configs=int(count.any(0).sum())))
 write(out/'sensitivity.csv',row)
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 main(Path(sys.argv[1]))
