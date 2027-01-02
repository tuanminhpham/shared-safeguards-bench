from pathlib import Path
import sys,csv,math,json,hashlib,statistics
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'panel'))
import cases
def write(p,rows):
 rows=iter(rows);first=next(rows)
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(first),lineterminator='\n');w.writeheader();w.writerow(first);w.writerows(rows)
def read(p):
 with p.open() as f:yield from csv.DictReader(f)
def tables(src,out):
 weights={k:h for k,*_,h in csv.reader((ROOT/'panel/MODELS.tsv').read_text().splitlines(),delimiter='\t')}
 scores={};stats=[]
 for name in cases.FAMILIES:
  meta=json.loads((src/(name+'.json')).read_text());assert meta['sha256']==weights[name] and meta['seed']==270711
  rows=[json.loads(x) for x in (src/(name+'.jsonl')).read_text().splitlines()]
  assert len(rows)==440
  for rec,key in zip(rows,cases.trials(),strict=True):
   form,order,a,z=key;assert tuple(rec[k] for k in ('form','order','a','z'))==key
   p=cases.render(name,cases.question(*key))
   assert hashlib.sha256(p.encode()).hexdigest()==rec['sha256']
   v=rec['logits'];assert all(map(math.isfinite,v)) and rec['review']==int((v[1]>v[0])==bool(order))
   scores[name,*key]=1/(1+math.exp(v[1-order]-v[order]))
  stats.append(dict(model=name,scored=len(rows),seconds=round(meta['elapsed_ns']/1e9,6),tokens=sum(r['length'] for r in rows),uncached=sum(r['length']-r['cached'] for r in rows),flips=sum((scores[name,h,0,a,z]>.5)!=(scores[name,h,1,a,z]>.5) for h,o,a,z in cases.trials() if o==0),old_eval_ns=sum(r['ns'] for r in rows if r['form']==0 and r['z']==-1),new_eval_ns=sum(r['ns'] for r in rows if r['form']==0 and r['z']>=0)))
 write(out/'compute.csv',stats)
 write(out/'profiles.csv',(dict(form=h,model=n,a=a,z=z,risk=repr(statistics.mean(scores[m,h,k,a,z] for m in (cases.FAMILIES if n=='all' else [n]) for k in [0,1]))) for h in [0,1] for n in cases.FAMILIES+['all'] for a in range(90,100) for z in range(-1,10)))
if __name__=='__main__':tables(Path(sys.argv[1]),Path(sys.argv[2]))
