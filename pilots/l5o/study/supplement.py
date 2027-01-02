"""Secondary accounting under ideal deadlines and fixed end-to-end observations."""
from physical import *
def main(d,folder):
 xs=[generate(i,False) for i in range(2400)]
 T=tab(d)
 log=[]
 for x in xs:
  e=x['e'];w=x['w'];s=schedule(x,T);a,b=truth(x)
  for m in (1,2,4):
   for p in ARMS:
    q,bad,n=specification(x,s,p,m);queue=s.get(p,s['new'])
    init=initial(p,q,n);visible=init
    for j in range(min(2,len(q))):visible=transition(p,n,q,bad,j,visible)
    err=sum(a)+sum(b[:m]);miss=(visible&bad).bit_count();valid=(visible&~bad).bit_count()
    for u in range(6):
     if u==w:continue
     qq=[i%4 for i in queue if i//4==u]
     mask=initial(p,qq,4);defects=sum(a[4*u+j]<<j for j in range(4))
     for j in range(min(2,len(qq))):mask=transition(p,4,qq,defects,j,mask)
     miss+=(mask&defects).bit_count();valid+=(mask&~defects).bit_count()
    log.append((m,p,err,miss,24+m-err,valid,(visible&bad).bit_count(),(visible&~bad).bit_count(),6+sum(y[0] for y in x['B'][:m])))
 by=[]
 for m in (1,2,4):
  for p in ARMS:
   subset=[r for r in log if r[0]==m and r[1]==p]
   v=[sum(q) for q in list(zip(*subset))[2:]]
   by.append(dict(fan=m,arm=p,**dict(zip(['invalid','missed','valid','completed','focal_missed','focal_done','all_reviews'],v))))
 write(d/'whole_parent.csv',by)
 a=[]
 for s in [1,2,0]:
  sub=[x for x in xs if s==0 or x['split']==s]
  a.append(dict(batch=s,n=len(sub),A_errors=sum(sum(truth(x)[0]) for x in sub),B0_errors=sum(x['eligible'] for x in sub),alarm=sum(x['B'][0][0] for x in sub),B0_silent=sum(x['eligible']*(1-x['B'][0][0]) for x in sub),B0_false=sum((1-x['eligible'])*x['B'][0][0] for x in sub),corrected=sum(x['before']=='HOLD' and x['after']=='ALLOW' for x in sub)))
 write(d/'evidence.csv',a)
 raw=[r for j in range(3) for r in read(folder/'test'/f'lane{j}.csv') if r['kind']!='check']
 cg=[]
 for kind,m,p in [('probe',1,p) for p in ['old','new']]+[('full',m,p) for m in (1,2,4) for p in ARMS]:
  sub=[r for r in raw if r['kind']==kind and int(r['fan'])==m and r['arm']==p]
  v=lambda k:sum(int(r[k]) for r in sub)
  actual=sum(int(r['used'])!=0 for r in sub)
  marked=[r for r in sub if (int(r['used'])&16)]
  ideal=sum(int(r['queue'].index('4')>=2) for r in sub) if kind=='probe' else ''
  cg.append(dict(stage=kind,fan=m,arm=p,trials=len(sub),children=v('children'),files=actual,service_s=round(v('served_ns')/1e9,6),read_late_gt_6ms=sum(int(r['read_start'])>6000000 for r in sub),B0_reads=len(marked),invalid_B0=sum((int(r['bad'])&16)>0 for r in marked),ideal_probe=ideal))
 write(d/'activity.csv',cg)
 # First matched pair of identical histograms with designated wave flipping from stopped to used.
 demo=[]
 for r in read(d/'histograms.csv'):
  if r['same']=='1' and r['old_H']=='0' and r['new_H']=='1':
   sub=[z for z in raw if z['kind']=='probe' and z['episode']==r['episode']]
   f={z['arm']:z for z in sub if z['wave']==r['wave']}
   if int(f['old']['used'])&16 or not int(f['new']['used'])&16:continue
   if any(sum(int(z['used'])//16 for z in sub if z['arm']==p)!=sum(int(v)>=2 for v in r[p]) for p in ['old','new']):continue
   demo=sorted(sub,key=lambda z:(z['wave'],z['arm']));break
 if demo:write(d/'example.csv',demo)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
