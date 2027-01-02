"""Hold out instruction groups and quantify the limits of sampling."""
from pathlib import Path
import sys,math
import numpy as np
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/k) for k in ('control','panel')]
import calibration as ca
import cases
def spot(out):
 rows=[]
 for k in [1,2,5,10,20,51,102]:
  den=math.comb(928,k)
  def n(t):return next(i for i in range(929) if 100*math.comb(928-i,k)<=(100-t)*den)
  def p(r):return 100*(1-math.comb(928-r,k)/den)
  rows.append(dict(swaps=k,min_for_95=n(95),min_for_99=n(99),detect_pct_24=p(24),detect_pct_100=p(100),detect_pct_928=p(928)))
 ca.write(out,'spot',rows)
def groups(out):
 cal,test,queue,sizes,records,_=ca.source()
 ds=dict(zip(ca.SPLITS,cases.load()))
 g=np.array([ds[r['split']]['groups'][r['source_index']] for r in records if r['role']=='calibration'])
 assert len(g)==782
 rng=np.random.default_rng(270529)
 metrics={(b,j,k):[] for b in ca.BUDGETS for j in range(2) for k in ('original','replace','random_replace')}
 counts=[]
 for d in range(2000):
  start=0;ids=[[],[],[],[]];swaps=0
  for size in sizes:
   row=np.arange(start,start+size);start+=size
   group=g[row];u=np.unique(group)
   held=np.isin(group,rng.permutation(u)[:len(u)//5])
   pool=rng.permutation(row[~held]);k=len(pool)//10
   reserve=pool[:k];original=pool[k:];swaps+=k
   drop=np.argsort(rng.random(len(original))-queue[original])[:k]
   current=np.concatenate([reserve,np.delete(original,drop)])
   random=np.concatenate([reserve,original[k:]])
   assert len(current)==len(random)==len(original)
   assert not np.intersect1d(group[held],g[pool]).size
   for t,x in zip(ids,[original,current,random,row[held]]):t.extend(x)
  counts.append([len(ids[0]),len(ids[-1]),swaps])
  allcal=cal[np.array(ids[:3])];unseen=cal[ids[3]]
  for b in ca.BUDGETS:
   q=np.percentile(allcal,100-b,axis=1,method='linear')
   tc=(test[:,None,:]>q).mean(0)*100;w=(unseen[:,None,:]>q).mean(0)*100
   a=(allcal>q[:,None,:]).mean(1)*100
   for i,k in enumerate(['original','replace','random_replace']):
    for j in range(2):
     metrics[b,j,k].append([a[i,j],tc[i,j],w[i,j],tc[i,j]-tc[0,j],w[i,j]-w[0,j]])
 rows=[]
 for (b,j,k),m in metrics.items():
  supplied,hit,cost,dh,dc=np.array(m).T
  rows.append(dict(budget=b,panel='AB'[j],policy=k,draws=len(m),mean_calibration_n=np.mean(counts,0)[0],mean_reserved_n=np.mean(counts,0)[2],mean_heldout_n=np.mean(counts,0)[1],
    on_supplied_pct=supplied.mean(),detection_pct=hit.mean(),delta_detection_pp=dh.mean(),on_heldout_pct=cost.mean(),delta_heldout_pp=dc.mean(),p025_delta=np.quantile(dc,.025),p975_delta=np.quantile(dc,.975),both_increase=int(((dh>0)&(dc>0)).sum()),detection_up_workload_down=int(((dh>0)&(dc<0)).sum())))
 ca.write(out,'heldout',rows)
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 out=Path(sys.argv[1]);spot(out);groups(out)
