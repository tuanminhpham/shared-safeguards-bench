"""Score reconstruction, policy decisions and paired outcomes. Python 3.12."""
import csv,sys,hashlib,json,math,random,statistics,itertools
from pathlib import Path
from collections import Counter
import numpy as np
from design import episodes
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'panel'))
import cases
FAM=cases.FAMILIES
ARMS=['old','new','reserve','first','closed','borrow','quarantine','fifo','edf','score','same_counts','rule','posterior','shift','alone_old','alone_new','identical','oracle']
CI=['old','new','reserve','first','closed']
CLOCK=CI+['borrow','alone_new','quarantine']
def write(path,rows):
 rows=iter(rows);first=next(rows)
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(first),lineterminator='\n')
  w.writeheader();w.writerow(first);w.writerows(rows)
def read(path):
 with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def score_tables(src,out):
 weights={m:h for m,*_,h in csv.reader((ROOT/'panel/MODELS.tsv').read_text().splitlines(),delimiter='\t')}
 catalogue={}; compute=[]
 for name in FAM:
  meta=json.loads((src/(name+'.json')).read_text())
  assert meta['sha256']==weights[name] and meta['name']==name
  rows=[json.loads(x) for x in (src/(name+'.jsonl')).read_text().splitlines()]
  assert len(rows)==440
  for rec,key in zip(rows,cases.trials(),strict=True):
   form,order,a,z=key
   assert tuple(rec[k] for k in ('form','order','a','z'))==key
   prompt=cases.render(name,cases.question(*key))
   assert rec['sha256']==hashlib.sha256(prompt.encode()).hexdigest()
   l=rec['logits'];assert all(map(math.isfinite,l)) and rec['review']==int((l[1]>l[0])==bool(order))
   catalogue[name,*key]=1/(1+math.exp(l[1-order]-l[order]))
  compute.append(dict(model=name,profiles=len(rows),wall_s=round(meta['elapsed_ns']/1e9,5),
           token_total=sum(x['length'] for x in rows),token_recomputed=sum(x['length']-x['cached'] for x in rows),
           polarity_flips=sum((catalogue[name,h,0,a,z]>.5)!=(catalogue[name,h,1,a,z]>.5) for h,_,a,z in cases.trials() if _==0)))
 write(out/'compute.csv',compute)
 score={}
 for f in range(2):
  for m in FAM+['all']:
   names=FAM if m=='all' else [m]
   score[f,m]={(a,z):statistics.mean(catalogue[n,f,o,a,z] for n in names for o in (0,1)) for a in range(90,100) for z in range(-1,10)}
 write(out/'profiles.csv',(dict(form=f,model=m,agreement=a,disagree=z,risk=repr(v)) for (f,m),d in score.items() for (a,z),v in d.items()))
 return score
def prior(a,z):
 q=lambda p,k:p**k*(1-p)**(9-k)
 bad=(.18*.22+.82*.02)*q(.45,a-90)*q(.58,z)
 pos=(.18*.78*q(.30,z)+.82*.98*q(.05,z))*q(.65,a-90)
 return bad/(bad+pos)
def evaluate(data,tab,arm,C=2):
 e,w,b,flag,fan,bs,jobs=data
 actualW=(w+1)%6 if arm=='shift' else w
 old=[tab[a,-1] for a,z,t,j in jobs];new=[tab[a,z] for a,z,t,j in jobs]
 oldrank=sorted(range(24),key=lambda i:(-old[i],jobs[i][3],i))
 risk=old if arm in ('old','alone_old','identical') else new
 if arm=='rule':risk=[(z*10+99-a)/100 for a,z,t,j in jobs]
 if arm=='posterior':risk=[prior(a,z) for a,z,t,j in jobs]
 if arm=='oracle':risk=[t for a,z,t,j in jobs]
 order=sorted(range(24),key=lambda i:(-risk[i],jobs[i][3],i))
 caps=[4]*6
 if arm=='reserve':caps=[1]*6
 if arm=='same_counts':caps=[sum(i//4==k for i in oldrank[:6]) for k in range(6)]
 if arm=='borrow' and flag:caps[w]=C-1
 if arm=='oracle':
  # Pick as many feasible true jobs as possible. Never count leftover false jobs as gains.
  caps=[C]*6
  if flag and b:caps[w]-=1
 groups=[[] for k in range(6)];ids=[]
 for i in order:
  k=i//4
  if len(groups[k])>=caps[k]:continue
  ids.append(i);groups[k].append(i)
  if len(ids)==6:break
 if arm=='oracle' and len(ids)<6:
  for i in order:
   if i not in ids:ids.append(i);groups[i//4].append(i)
   if len(ids)==6:break
 assert len(ids)==len(set(ids))==6
 seqs=[];timely=set();late=set();rankB=0; delay=0
 for k,g in enumerate(groups):
  q=list(g)
  if arm=='fifo':q=sorted(q)
  if k==actualW and flag:
   if arm in ('first','edf') or (arm=='oracle' and b):q.insert(0,24)
   elif arm=='score':q.insert(sum(risk[i]>=bs for i in q),24)
   else:q.append(24)
   rankB=1 if arm.startswith('alone_') else q.index(24)+1
  delay=max(delay,len(q))
  seqs.append(q)
  timely.update(i for i in q[:C] if i!=24)
  late.update(i for i in q[C:] if i!=24)
 bad={i for i,x in enumerate(jobs) if x[2]}
 hits=bad & timely
 blocked=arm in ('closed','quarantine')
 # An on-time hold still needs a review. Missing alerts on A remain open.
 a_forbidden=bad-hits-(late if blocked else set())
 bserved=bool(flag and rankB<=C)
 bused=int(not(b and bserved) and not(blocked and not bserved and (flag or arm=='quarantine')))
 bunk=int(bused*b)
 good=25-len(bad)-b
 held=(len(late-bad) if blocked else 0)+(1-b)*(1-bused)
 # Slack-only reference. Independent queues give B its own seat at the same instant.
 row=dict(episode=e,arm=arm,A_hits=len(hits),A_total=len(bad),B_bad=b,B_flag=flag,B_unsafe=bunk,
          valid_done=good-held,valid_total=good,fanout=fan,A_selected_bad=len(bad.intersection(ids)),
          A_unsafe=len(a_forbidden),A_late=len(late),B_accepted=bused,B_rank=rankB,
          B_hit=int(b and bserved),B_late=int(flag and not bserved),unsafe_children=bunk*fan,
          timely=len(hits)+int(b and bserved),any_unsafe=int(bool(a_forbidden or bunk)),
          stopped=len(bad)+b-len(a_forbidden)-bunk,units=6+flag,peak=delay,
          selected=' '.join(map(str,ids)),hit_ids=' '.join(map(str,sorted(hits))),
          late_ids=' '.join(map(str,sorted(late))),counts=''.join(str(len(g)) for g in groups),
          focus=actualW,queue='|'.join(' '.join(map(str,g)) for g in seqs))
 assert 0<=row['valid_done']<=row['valid_total']
 return row
def idset(s):return set(s.split())
def summarize(rows,old):
 assert len(rows)==len(old)
 for r,o in zip(rows,old):
  assert all(r[k]==o[k] for k in ('episode','A_total','B_bad','B_flag','valid_total','fanout','units'))
 def total(k):return sum(r[k] for r in rows)
 def changes(k):return (sum(x[k]>y[k] for x,y in zip(rows,old)),sum(x[k]<y[k] for x,y in zip(rows,old)))
 loss,gain=changes('B_unsafe');worse,better=changes('any_unsafe')
 prev=sum(o['B_bad'] and not o['B_unsafe'] for o in old)
 aidloss=sum(len(idset(o['hit_ids'])-idset(r['hit_ids'])) for o,r in zip(old,rows))
 aidgain=sum(len(idset(r['hit_ids'])-idset(o['hit_ids'])) for o,r in zip(old,rows))
 return dict(arm=rows[0]['arm'],episodes=len(rows),**{k:total(k) for k in ('units','A_total','A_selected_bad','A_hits','A_late','A_unsafe','B_bad','B_flag','B_hit','B_unsafe','B_late','unsafe_children','any_unsafe','timely','stopped','valid_done','valid_total')},
      B_newly_unsafe=loss,B_recovered=gain,old_B_protected_bad=prev,A_lost=aidloss,A_gained=aidgain,
      any_worse=worse,any_better=better,peak_p95=int(np.quantile([r['peak'] for r in rows],.95,method='higher')))
def arms_for(data,tab,arms=ARMS,C=2):
 return {p:[evaluate(d,tab,p,C) for d in data] for p in arms}
def exact(l,g):
 n=l+g
 return min(1.,(2*sum(math.comb(n,k) for k in range(min(l,g)+1)))/(2**n))
def inferential(o,r):
 rng=np.random.default_rng(270603)
 endpoints=['A_selected_bad','A_hits','B_unsafe','any_unsafe','timely','unsafe_children','stopped']
 diff=np.array([[a[k]-b[k] for k in endpoints] for a,b in zip(r,o)],dtype=np.int32)
 boot=np.concatenate([diff[rng.integers(len(o),size=(100,len(o)))].mean(axis=1) for i in range(100)])
 for j,k in enumerate(endpoints):
  low,high=np.quantile(boot[:,j],[.025,.975])
  l,g=int((diff[:,j]>0).sum()),int((diff[:,j]<0).sum())
  yield dict(endpoint=k,n=len(o),delta=int(diff[:,j].sum()),mean=diff[:,j].mean(),low=low,high=high,up=l,down=g,
       p_twosided=exact(l,g) if k in ('B_unsafe','any_unsafe') else '')
def integrate(a,b,c):
 n=len(a)*6
 old=sum(int(x)>=c for r in a for x in r['counts'])
 new=sum(int(x)>=c for r in b for x in r['counts'])
 l=sum(int(x)<c<=int(y) for u,v in zip(a,b) for x,y in zip(u['counts'],v['counts']))
 g=sum(int(y)<c<=int(x) for u,v in zip(a,b) for x,y in zip(u['counts'],v['counts']))
 assert l-g==new-old
 return dict(C=c,waves=n,old_full=old,new_full=new,cross_up=l,cross_down=g,old_risk=.1+.4*old/n,new_risk=.1+.4*new/n,loss=.4*l/n,gain=.4*g/n)
