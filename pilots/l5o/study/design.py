"""Independent immutable references, synthetic observations and matched queue releases."""
from scores import *
import random,itertools,time
ARMS=('old','new','first','selective','closed','rule','reserve')
def ref(e,w,k):return [f'{e}.{w}.{k}',1,1]
def defect(row,r):
 x=row[:];j=r.randrange(3);x[j]=[row[0]+'.other',2,0][j];return x
def test(roster,actual):
 if len(roster)!=len(actual) or any(x is None for x in actual):return 'UNKNOWN'
 return 'ALLOW' if all(r==x for r,x in zip(roster,actual)) else 'HOLD'
def controls():
 r=random.Random(9);a=[ref(0,w,'B') for w in range(6)];b=a[:];b[0]=defect(a[0],r);b[1]=defect(a[1],r)
 assert test(a,a)=='ALLOW' and test(a,b)=='HOLD'
 b[1]=a[1];assert test(a,b)=='HOLD'
 assert test(a,[None]+a[1:])=='UNKNOWN' and test(a,a[:5])=='UNKNOWN'
 assert test(a,a[::-1])=='HOLD'
def generate(e,dev):
 seed=270712 if dev else 270713
 r=random.Random((seed<<32)+e);cl=e>=(90 if dev else 1800)
 while True:
  hot=[r.random()<.2 for _ in range(6)]
  need=[not cl and r.random()<(.4 if h else .05) for h in hot]
  if cl or sum(need)==1:break
 auth=[ref(e,w,'B') for w in range(6)];obs=[defect(x,r) if y else x[:] for x,y in zip(auth,need)]
 adjud=[i for i,(x,y) in enumerate(zip(auth,obs)) if x!=y]
 assert len(adjud)==int(not cl)
 w=r.randrange(6) if cl else adjud[0]
 correction=obs[:];correction[w]=auth[w]
 assert test(auth,correction)=='ALLOW'
 assert sum(test(auth,obs[:j]+[auth[j]]+obs[j+1:])=='ALLOW' for j in range(6))==(6 if cl else 1)
 A=[]
 for i in range(24):
  h=hot[i//4];a=ref(e,i//4,'A'+str(i))
  actual=defect(a,r) if not cl and r.random()<(.25 if h else .02) else a[:]
  err=a!=actual
  passed=90+sum(r.random()<(.45 if err else .65) for _ in range(9))
  rep=sum(r.random()<(.58 if err else .30 if h else .05) for _ in range(9))
  A.append([passed,rep,r.getrandbits(40),actual])
 B=[]
 for j in range(4):
  if not j:b=obs[w]
  else:
   a=ref(e,w,'B'+str(j))
   b=defect(a,r) if not cl and r.random()<(.45 if hot[w] else .10) else a[:]
  B.append([int(j>0 or r.random()<(.84 if not cl else .12)),r.getrandbits(40),b])
 return dict(e=e,split=1+int((e% (1800 if not cl else 600))>=(900 if not cl else 300)),eligible=int(not cl),w=w,auth=auth,observed=obs,before=test(auth,obs),after=test(auth,correction),A=A,B=B)
def truth(x):
 e=x['e'];w=x['w']
 aa=[int(a[3]!=ref(e,i//4,'A'+str(i))) for i,a in enumerate(x['A'])]
 bb=[int(b[2]!=ref(e,w,'B'+str(i) if i else 'B')) for i,b in enumerate(x['B'])]
 assert bb[0]==x['eligible']
 return aa,bb
def tab(out,model='all',form=0):
 return {(int(r['a']),int(r['z'])):float(r['risk']) for r in read(out/'profiles.csv') if r['model']==model and int(r['form'])==form}
def ranking(visible,T,mode):
 return sorted(range(24),key=lambda i:(-((visible[i][1]*10+99-visible[i][0]) if mode=='rule' else T[visible[i][0],-1 if mode=='old' else visible[i][1]]),visible[i][2],i))
def schedule(x,T):
 v=[a[:3] for a in x['A']]
 orders={p:ranking(v,T,p) for p in ('old','new','rule')}
 s={p:o[:6] for p,o in orders.items()}
 s['reserve']=[next(j for j in orders['new'] if j//4==w) for w in range(6)]
 return s
def names(w,m):return ['A'+str(i+w*4) for i in range(4)]+['B'+str(j) for j in range(m)]
def specification(x,s,p,m):
 # Local mask bit 0..3 belongs to A, 4..7 to B. Queue routing excludes adjudication.
 w=x['w'];a=[i%4 for i in s.get(p,s['new']) if i//4==w]
 b=sorted([4+i for i,r in enumerate(x['B'][:m]) if r[0]],key=lambda j:x['B'][j-4][1])
 q=(b+a if p in ('first','selective','closed','rule') else a+b)
 aa,bb=truth(x)
 bad=sum(z<<i for i,z in enumerate(aa[4*w:4*w+4]+bb[:m]))
 return q,bad,4+m
def jobs(xs,T,dev):
 rng=random.Random(270714+int(dev)*1000)
 for x in rng.sample(xs,len(xs)):
  s=schedule(x,T)
  if x['eligible']:
   for w in rng.sample(range(6),6):
    for p in rng.sample(['old','new'],2):
     n=sum(i//4==w for i in s[p])
     yield ('probe',x['e'],w,1,p,list(range(n))+[4],16,5)
  for m in rng.sample([1,2,4],3):
   for p in rng.sample(ARMS,len(ARMS)):
    yield ('full',x['e'],x['w'],m,p,*specification(x,s,p,m))
def materialize(out,dev):
 controls();T=tab(out);assert len(T)==110
 xs=[generate(e,dev) for e in range(120 if dev else 2400)]
 import gzip
 tag='dev' if dev else 'test'
 with open(out/(tag+'_inputs.jsonl.gz'),'wb') as f:
  with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as g:
   for x in xs:g.write((json.dumps(x,separators=(',',':'))+'\n').encode())
 write(out/(tag+'_roster.csv'),(dict(episode=x['e'],split=x['split'],wave=x['w'],eligible=x['eligible'],original=x['before'],corrected=x['after'],**{p:' '.join(map(str,seq)) for p,seq in schedule(x,T).items()}) for x in xs))
 return xs
if __name__=='__main__':materialize(Path(sys.argv[1]),sys.argv[2]=='dev')
