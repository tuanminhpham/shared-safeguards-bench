"""Paired estimates. Each bootstrap draws whole roots. No rows are dropped."""
from verify import *
import numpy as np
def rate(a,b):return round(100*a/b,7) if b else ''
def pct(z):return round(float(z)*100,7)
def indices(rows):
 return {(r['episode'],r['fan'],r['arm']):r for r in rows if r['kind']=='full'}
def count(x):return x.bit_count()
def masks(mask,w,m):return ' '.join(v for i,v in enumerate(names(w,m)) if mask&(1<<i))
def shadow(xs,f,pr,out):
 rows=[];probes={r['episode']:r for r in pr}
 for x in xs:
  e=x['e'];w=x['w']
  for p in ARMS:
   row=f[e,4,p];bad=row['bad'];used=row['used'];yes=x['eligible'] and p in ['old','new']
   rows.append(dict(episode=e,split=x['split'],arm=p,critical=x['eligible'],mandatory=masks(bad,w,4),missed=masks(bad&used,w,4),done=count(used&~bad),valid=8-count(bad),eligible=int(yes),drill_hits=probes[e][p+'_read'].count('1') if yes else 0,linked_hits=probes[e][p+'_H'] if yes else 0))
 write(out/'shadow_input.csv',rows)
def primary(pr,out):
 cols=['old_U','new_U','old_H','new_H','change_U','change_H','D','old_shift','new_shift']
 a=np.array([[r[k] for k in cols] for r in pr]);n=len(pr);bs=np.random.default_rng(270715)
 draws=np.stack([a[bs.integers(n,size=(100,n))].mean(axis=1) for _ in range(100)]).reshape(10000,-1)
 z=[]
 for j,k in enumerate(cols):
  v=draws[:,j]
  z.append(dict(metric=k,estimate=pct(a[:,j].mean()),lo=pct(np.quantile(v,.025)),hi=pct(np.quantile(v,.975)),sim_lo=pct(np.quantile(v,.025/3)),sim_hi=pct(np.quantile(v,1-.025/3)),n=n))
 write(out/'paired.csv',z)
 sub=[]
 for s in [1,2,0]:
  v=a[[i for i,r in enumerate(pr) if s==0 or r['split']==s]]
  sub.append(dict(split=s,n=len(v),**{k:pct(col.mean()) for k,col in zip(cols,v.T)},old_only=int(sum(v[:,2]>v[:,3])),new_only=int(sum(v[:,2]<v[:,3])),both=int(sum((v[:,2]+v[:,3])==2)),unchanged_zero=int(sum((v[:,2]+v[:,3])==0))))
 write(out/'by_batch.csv',sub)
 return {r['metric']:r for r in z}
def full(xs,f,out):
 rows=[];allpairs=[];strict={};comp=[]
 for m in [1,2,4]:
  for p in ARMS:
   detail=[]
   for x in xs:
    e=x['e'];w=x['w'];r=f[e,m,p];bad=r['bad'];used=r['used'];n=r['n'];q=r['q'];req=sum(1<<i for i in q)
    base=f[e,m,'old'];prior=f[e,m,'first'];assert base['bad']==bad==prior['bad']
    lost=bad&used&~base['used'];saved=bad&base['used']&~used
    missed=bad&used;valid=n-count(bad);done=count(used&~bad)
    detail.append(dict(eligible=x['eligible'],bad=count(bad),badA=count(bad&15),miss=count(missed),episode_miss=int(missed>0),missA=count(missed&15),missB=count(missed>>4),B0=int(bool(missed&16)),missA_unselected=count(missed&15&~req),missB_silent=count((missed&~req)>>4),miss_alerted=count(missed&req),lost_A=count(lost&15),lost_B=count(lost>>4),saved_A=count(saved&15),saved_B=count(saved>>4),lost_to_first=count(missed&~prior['used']),valid=valid,done=done,clean_valid=int(not x['eligible'])*valid,clean_done=int(not x['eligible'])*done,ideal=count(bad&r['target']),mismatch=int(used!=r['target']),reviews=len(q),all_reviews=6+count(req>>4),wall_ns=r['spent'],read_ns=r['start'],finished_ns=r['stop']))
    if m==4 and p in ('selective','first'):comp.append((e,p,count(missed),count(bad),done,valid))
   a={k:sum(v[k] for v in detail) for k in detail[0]}
   if p=='old':old=a
   assert a['all_reviews']==old['all_reviews'] and a['miss']==a['missA_unselected']+a['missB_silent']+a['miss_alerted']
   row=dict(fan=m,arm=p,**a,miss_pct=rate(a['miss'],a['bad']),retain_pct=rate(a['done'],old['done']),clean_pct=rate(a['clean_done'],a['clean_valid']),p95_read_ms=round(float(np.quantile([r['read_ns'] for r in detail],.95))/1e6,6))
   rows.append(row)
   if p=='selective':strict[m]=row
 write(out/'policies.csv',rows)
 data={(e,p):(miss,bad,done,valid) for e,p,miss,bad,done,valid in comp}
 a=np.array([[data[e,'selective'][0],data[e,'first'][0],data[e,'first'][1],data[e,'selective'][2],data[e,'first'][2],data[e,'first'][3]] for e in range(2400)])
 def contrast(s):return np.stack([(s[...,0]-s[...,1])/s[...,2],(s[...,3]-s[...,4])/s[...,5]],axis=-1)
 rng=np.random.default_rng(270716)
 samples=[]
 for _ in range(100):
  idx=np.concatenate([rng.integers(lo,hi,size=(100,hi-lo)) for lo,hi in [(0,900),(900,1800),(1800,2100),(2100,2400)]],axis=1)
  samples.append(contrast(a[idx].sum(axis=1)))
 bs=np.concatenate(samples)
 test=[]
 for j,name in enumerate(['missed_invalid','valid_work']):
  test.append(dict(metric=name,estimate=pct(contrast(a.sum(axis=0))[j]),lo=pct(np.quantile(bs[:,j],.025)),hi=pct(np.quantile(bs[:,j],.975))))
 write(out/'multi.csv',test)
 return strict[4],test[0]
def probe_secondary(xs,obs,out):
 variants=[];rows=[]
 for h in (0,1):
  for name in cases.FAMILIES+['all']+(['rule'] if h==0 else []):
   T=tab(out,'all' if name=='rule' else name,h)
   vals=[]
   for x in xs[:1800]:
    s=schedule(x,T);a,b=truth(x)
    counts=lambda p:[sum(i//4==w for i in s[p]) for w in range(6)]
    def hits(p):return sum(a[i] for w in range(6) for i in [i for i in s[p] if i//4==w][:2])
    p='rule' if name=='rule' else 'new'
    vals.append((x['e'],x['w'],counts('old'),counts(p),hits('old'),hits(p)))
   def estimate(z,C,shift=0):
    a=np.array([[sum(i>=C for i in v)/6,sum(i>=C for i in u)/6,int(v[(w+shift)%6]>=C),int(u[(w+shift)%6]>=C)] for e,w,v,u,_,_ in z])
    a0,a1,b0,b1=a.mean(axis=0)
    return dict(n=len(z),old_U=pct(a0),new_U=pct(a1),old_H=pct(b0),new_H=pct(b1),D=pct(b1-b0-a1+a0))
   variants.append(dict(form=h,model=name,old_A=sum(r[4] for r in vals),new_A=sum(r[5] for r in vals),**estimate(vals,2)))
   if h==0 and name=='all':
    for C in range(1,6):
     rows.append(dict(subset='all',C=C,**estimate(vals,C)))
    rows.append(dict(subset='shift',C=2,**estimate(vals,2,1)))
    for subset,z in [('same_histogram',[r for r in vals if sorted(r[2])==sorted(r[3])]),('same_order',[r for r in vals if r[2]==r[3]]),('identical',[(e,w,v,v,i,i) for e,w,v,u,i,j in vals]),('separate',[(e,w,[0]*6,[0]*6,i,i) for e,w,v,u,i,j in vals])]:
     if z:rows.append(dict(subset=subset,C=2,**estimate(z,2)))
    write(out/'histograms.csv',(dict(episode=e,wave=w,old=''.join(map(str,v)),new=''.join(map(str,u)),same=int(sorted(v)==sorted(u)),old_H=int(v[w]>=2),new_H=int(u[w]>=2)) for e,w,v,u,i,j in vals))
 write(out/'variants.csv',variants);write(out/'capacity.csv',rows)
def conclusion(out,h,sel,m):
 h1=h['D']['lo']>0 and h['change_H']['lo']>0 and h['D']['estimate']>=5
 h2=max(h['new_U']['sim_hi'],h['old_H']['sim_hi'])<100/3<h['new_H']['sim_lo']
 h3=m['hi']<0 and sel['retain_pct']>=98 and sel['lost_A']+sel['lost_B']==0
 report=dict(H1=h1,H2_lab=h2,H2_owner=None,H3_conditions=h3,H3_test_reached=h1 and h2,owner_adoption=None)
 (out/'decision.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':
 out=Path(sys.argv[1]);folder=Path(sys.argv[2]);xs,obs,pr=check(out,folder,False);f=indices(obs);shadow(xs,f,pr,out)
 h=primary(pr,out);sel,m=full(xs,f,out);conclusion(out,h,sel,m);probe_secondary(xs,obs,out)
