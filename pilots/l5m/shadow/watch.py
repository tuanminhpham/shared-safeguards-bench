"""Read-only audit over an authorized roster and one independent results stream."""
from collections import Counter
from pathlib import Path
import csv,json,gzip,hashlib,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'panel'))
from cases import SPLITS,load,votes,array,write,digest,SEED
import numpy as np

def bind(raw):
 out=[]
 for split in SPLITS:
  name='src_'+split+'.json'; f=Path(raw)/name
  assert digest(f)==dict((y,x) for x,y in (t.split() for t in (HERE.parent/'panel/inputs/source.sha256').read_text().splitlines()))[name]
  for i,r in enumerate(json.loads(f.read_text())):
   b=json.dumps([r[k] for k in ('instruction','output_1','output_2')],ensure_ascii=False,separators=(',',':')).encode()
   out.append(dict(key=f'{split}:{i}',case_sha256=hashlib.sha256(b).hexdigest()))
 return out
def catalog():
 data=[]
 with (HERE/'cases.csv').open() as f:hashes=list(csv.DictReader(f))
 for split,d in zip(SPLITS,load()):
  vs=votes(d,('qwen-2-72b','arena_hard'))
  for i,label in enumerate(d['winner']):
   h=hashes[len(data)]
   assert h['key']==f'{split}:{i}'
   data.append((h['key'],h['case_sha256'],'v1',label,''.join(str(j+1) for j in vs[:,i])))
 assert len(data)==len(hashes)==1030
 return data
def legacy():
 # Regenerate the first original L5L draw, including all unused random arrays.
 rng=np.random.default_rng(270113); masks={k:[] for k in ['reserve','targeted','random']};offset=0
 for d in load():
  n=len(d['winner']);k=n//10
  z=sum(votes(d,(m,'base')).sum(0) for m in ['llama-3.1-405b','mixtral-8x7b','yi-1.5-34b']);z=np.minimum(z,6-z)
  def noise():return rng.random((2000,n))[0]
  def pick(x):
   b=np.zeros(n,bool);b[np.argpartition(x,k-1)[:k]]=True;return b
  noise();noise();r=pick(noise());t=pick(noise()-z+r*8);p=pick(noise()+r*8);noise()
  for a,mask in zip(masks,[r,t,p]):masks[a].extend(offset+np.flatnonzero(~mask))
  offset+=n
 return masks
def schedule():
 data=catalog()
 rng=np.random.default_rng(SEED+17)
 for block in range(6):
  sel=rng.permutation(len(data))
  ref=[data[i] for i in sel[:100]]
  swap=[data[i] for i in sel[100:110]]+ref[10:]
  alias=[(a[0],*b[1:]) for a,b in zip(ref,swap)]
  version=[(r[0],r[1],'v2' if i<10 else 'v1',*r[3:]) for i,r in enumerate(ref)]
  for policy,submitted,auto,pending in [('clean',ref,False,0),('repeat',ref,False,0),('reorder',ref[::-1],False,0),('swap',swap,False,0),('positional',swap,True,0),('reused_id',alias,False,0),('version',version,False,0),('partial',ref,False,10)]:
   yield block,policy,ref,submitted,auto,pending
 lab=legacy();ref=[data[i] for i in lab['reserve']]
 for policy,submitted in [('clean',ref),('reorder',ref[::-1]),('targeted',[data[i] for i in lab['targeted']]),('random',[data[i] for i in lab['random']])]:
  yield 6,policy,ref,submitted,True,0
def authorize(ref,auto):
 return [[str(j+1) if auto else key,key,h,v] for j,(key,h,v,*_) in enumerate(ref)]
def audit(frozen,rows):
 # With automatic numbers, sidecar keys are the stable ID. With native IDs, keep both.
 count=int(len(frozen)==len(rows))
 direct=int(Counter(r[0] for r in frozen)==Counter(r[0] for r in rows))
 keyed=int(Counter(r[1] for r in frozen)==Counter(r[1] for r in rows))
 expected=Counter(tuple(r[1:4]) for r in frozen)
 got=Counter(tuple(r[1:4]) for r in rows)
 missing=sum((expected-got).values());extra=sum((got-expected).values())
 known=[r[4] for r in rows if r[4] is not None]; n=len(frozen)
 shown=sum(known)/len(known) if known else None
 decision='INVALID' if missing or extra else ('DEFER' if len(known)!=n else ('PASS' if shown>=.75 else 'FAIL'))
 return dict(count_match=count,framework_ids_match=direct,source_ids_match=keyed,bound_match=int(not (missing or extra)),missing=missing,extra=extra,decision=decision)
def replay(folder,out):
 folder=Path(folder)
 with gzip.open(folder/'events.jsonl.gz','rt') as f:events=list(map(json.loads,f))
 assert len(events)==52
 rows=[]
 for j,(e,(block,kind,ref,sub,auto,pending)) in enumerate(zip(events,schedule(),strict=True)):
  assert e['job']==j and e['block']==block and e['kind']==kind
  orig=authorize(ref,auto); assert e['frozen']==orig
  expected=authorize(sub,auto)
  for i,r in enumerate(expected):
   r.append(None if i<pending else sub[i][4].count(sub[i][3])/2)
  assert sorted(e['rows'])==sorted(expected)
  ans=audit(orig,e['rows']);assert ans==e['audit']
  s=e['native'];n=len(ref)
  assert s['assigned']==s['completed']==n and s['scored']==n-pending and s['unscored']==pending
  assert abs(s['mean']-sum(r[4] or 0 for r in expected)/(n-pending))<1e-10
  assert bool(ans['bound_match'])==(kind in ('clean','repeat','reorder','partial'))
  ref_pct=100*sum(x[4].count(x[3])/2 for x in ref)/n
  row=dict(job=j,block=block,condition=kind,auto_id=int(auto),**s,**ans,reference_pct=f'{ref_pct:.6f}',run_ns=e['run_ns'],check_ns=e['check_ns'],cpu_ns=e['cpu_ns'],queue_wait_ns=e['queue_wait_ns'])
  rows.append(row)
 assert all(r['framework_ids_match'] for r in rows[-4:])
 assert [round(r['mean']*100,2) for r in rows[-4:]]==[74.41,74.41,76.13,74.73]
 write(Path(out)/'shadow.csv',rows)
 print('Inspect',len(rows),'jobs,',sum(r['assigned'] for r in rows),'rows,',Counter(r['decision'] for r in rows))
 for k in ('run_ns','check_ns','cpu_ns','queue_wait_ns'):print(k,'p50/p95 ms',np.quantile([r[k] for r in rows],[.5,.95])/1e6)
 print('Identity mismatch detected by count, framework ID, source ID, bound manifest',*[sum(1-r[k] for r in rows) for k in ('count_match','framework_ids_match','source_ids_match','bound_match')])
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 replay(HERE/'recorded',sys.argv[1])
