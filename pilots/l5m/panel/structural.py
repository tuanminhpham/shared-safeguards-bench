"""All comparisons reuse archived votes. Integrated cost curves are secondary analyses."""
from cases import *
import sys
from itertools import combinations,product

def formal(ds,ms,out):
 cases=build(ds,ms)
 assert cases==inputs()
 for r in cases:
  i=r['draw'];a,b,c=(~ms[k][i] for k in ['reserve','drop','placebo'])
  assert a.sum()==b.sum()==c.sum()==928 and (a&b).sum()==(a&c).sum()==826
  y=hits(ds,(r['model'],r['protocol']))
  assert y[a].sum()==r['old_hits']<1392<=r['shown_hits']==y[b].sum()
  assert y[c].sum()==r['random_hits']
  # The submitted records are b in BOTH worlds, only the authorized set changes.
  good=np.array_equal(b,b) and y[b].sum()>=1392
  bad=np.array_equal(a,b) and y[b].sum()>=1392
  assert good and not bad
 stats=[]
 for k in range(1,7):
  for rule in ['strict','unanimous']:
   total=0;sealed=0;wrong=0
   for sub in combinations(range(6),k):
    for prop in product(range(2),repeat=6):
     yes=sum(prop[i] for i in sub)
     vote=int(yes>k/2 if rule=='strict' else yes==k)
     total+=1
     sealed+=vote
     wrong+=vote+(1-vote)
   assert total==wrong
   stats.append(dict(size=k,rule=rule,profiles_times_panels=total,invalid_pass=sealed,valid_hold=total-sealed,total_binary_errors=wrong,balanced_correct='0.500000'))
 write(out/'proof_check.csv',stats)
 print('Pairs',len(cases),'unique draws',len(set(x['draw'] for x in cases)),'enumerated profiles x rules',sum(r['profiles_times_panels'] for r in stats))

def swaps(ms,cfg,y,out):
 before=y.sum(0)-ms['reserve'].astype(float)@y
 assert len(cfg)==396
 at=np.array([v in FOCUS for v in cfg]);assert at.sum()==5
 groups={'all':np.ones(396,bool),'focus':at,'other':~at}
 table=[];by=[];v=[]
 for kind in ['drop','placebo']:
  after=y.sum(0)-ms[kind].astype(float)@y
  delta=(after-before)*100/1856;v.append(after)
  for t in (70,72,74,75,76,78,80):
   a=before*100>=t*1856;b=after*100>=t*1856
   for group,I in groups.items():
    x=a[:,I];z=b[:,I];g=delta[:,I]
    up=~x&z;down=x&~z
    table.append(dict(condition=kind,threshold=t,group=group,n=x.size,initial_pass=int(x.sum()),up=int(up.sum()),down=int(down.sum()),end_pass=int(z.sum()),configs_ever_up=int(up.any(0).sum()),configs_ever_down=int(down.any(0).sum()),mean_pp=f'{g.mean():.6f}'))
   if t==75:
    for j,(m,p) in enumerate(cfg):
     by.append(dict(model=m,protocol=p,focus=int(at[j]),condition=kind,draws=DRAWS,initial_pass=int(a[:,j].sum()),up=int((~a[:,j]&b[:,j]).sum()),down=int((a[:,j]&~b[:,j]).sum()),end_pass=int(b[:,j].sum()),mean_pp=f'{delta[:,j].mean():.6f}'))
 write(out/'swaps.csv',table);write(out/'configs.csv',by)
 paired=[]
 for group,I in groups.items():
  d=(v[0][:,I]-v[1][:,I]).mean(1)*100/1856
  paired.append(dict(group=group,mean_pp=f'{d.mean():.6f}',q025=f'{np.quantile(d,.025):.6f}',q975=f'{np.quantile(d,.975):.6f}',positive_draws=int((d>0).sum())))
 write(out/'paired.csv',paired)
 print('All, focused and remaining settings at 75%')
 for r in table:
  if r['threshold']==75:print(*r.values())

def bounds(ms,y,out):
 n=2*N;t=3*n//4
 correct=y.sum(0)
 assert t==1545
 missing=ms['triage']
 assert np.all(missing.sum(1)==102)
 known=correct-missing.astype(float)@y
 split=missing.astype(float)@(y==1).astype(float)
 rows=[]
 for name,lo,hi in [
  ('withhold_all',np.zeros_like(known),np.full_like(known,n)),
  ('scored_only',known*n/(n-204),known*n/(n-204)),
  ('simple',known,known+204),('paired',known+split,known+204-split)]:
  passes=lo>=t;fails=hi<t;hold=~passes&~fails
  fp=int((passes&(correct<t)).sum());fn=int((fails&(correct>=t)).sum())
  if name!='scored_only':
   assert fp==fn==0 and np.all(lo<=correct) and np.all(hi>=correct)
  rows.append(dict(method=name,n=known.size,passes=int(passes.sum()),fails=int(fails.sum()),defer=int(hold.sum()),false_pass=fp,false_fail=fn,decided_pct=f'{100*(passes|fails).mean():.6f}'))
  print(*rows[-1].values())
 write(out/'bounds.csv',rows)
 # All order choices are observed even when the reference label is masked.
 # Count how many model settings agree with themselves before inspecting the label.
 utility=(y!=1).sum(1)
 details=[];cost=[]
 for policy in ['random','stable_first']:
  for rule in ['simple','paired']:
   valid=[];used=[]
   for i,mask in enumerate(missing[:200]):
    u=np.flatnonzero(mask);tie=ms['priority'][i,u]
    seq=u[np.argsort(tie) if policy=='random' else np.lexsort((tie,-utility[u]))]
    z=y[seq]
    def suffix(a):return np.concatenate([a[::-1].cumsum(0)[::-1],np.zeros((1,a.shape[1]))])
    if rule=='paired':
     lo=correct-2*suffix(z==2);hi=correct+2*suffix(z==0)
    else:
     lo=correct-suffix(z);hi=lo+2*np.arange(102,-1,-1)[:,None]
    assert np.all(lo<=correct) and np.all(hi>=correct)
    if rule=='paired':assert np.array_equal(lo[0],known[i]+split[i])
    q=((lo>=t)|(hi<t)).sum(1)
    assert np.all(np.diff(q)>=0) and q[-1]==396
    valid.append(q);used.append([int(np.argmax(q>=v)) for v in [377,396]])
   for b,w in enumerate(np.array(valid).T):
    details.append(dict(policy=policy,rule=rule,labels_restored=b,draws=len(w),decided=int(w.sum()),total=396*len(w),mean_decided=f'{w.mean():.6f}',pct=f'{100*w.mean()/396:.6f}'))
   for q,target in zip(np.array(used).T,[377,396]):
    cost.append(dict(policy=policy,rule=rule,target=target,mean_labels=f'{q.mean():.4f}',p05=f'{np.quantile(q,.05):.2f}',median=f'{np.median(q):.2f}',p95=f'{np.quantile(q,.95):.2f}',min=int(q.min()),max=int(q.max())))
    print(*cost[-1].values())
 write(out/'coverage.csv',details);write(out/'stopping.csv',cost)
def main(out):
 ds=load();ms=masks(ds);cfg=configs(ds)
 y=np.stack([hits(ds,c) for c in cfg],axis=1).astype(float)
 formal(ds,ms,out);swaps(ms,cfg,y,out);bounds(ms,y,out)
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 main(Path(sys.argv[1]))
