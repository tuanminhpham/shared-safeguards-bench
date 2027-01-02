"""Primary paired analysis. Each pooled sample comprises 120 pairs in three mappings."""
from cases import *
from itertools import combinations
import math,sys
from collections import Counter
names=['Qwen','SmolLM2','Phi','Llama','Gemma','Granite']
formats=['A_hold','A_pass','HP','pooled']
views=['blind','clean','changed','below']
def fmt(n):return f'{n:.6f}'
def labels(d):
 blocks={k:[] for k in views};compute=[]
 sha={r[0]:r[-1] for r in csv.reader((ROOT/'MODELS.tsv').read_text().splitlines(),delimiter='\t')}
 for model in names:
  meta=json.loads((d/(model+'.json')).read_text());assert meta['name']==model and meta['sha256']==sha[model]
  rows=list(map(json.loads,(d/(model+'.jsonl')).read_text().splitlines()))
  assert len(rows)==1116
  by={k:[] for k in views}
  for (v,i,key,n),r in zip(trials(),rows,strict=True):
   h=hashlib.sha256(render(model,question(v,i,key,n)).encode()).hexdigest()
   assert (v,i,key,h)==tuple(r[k] for k in ['format','case','view','sha256'])
   x,y=r['logits']
   assert math.isfinite(x) and math.isfinite(y)
   assert 0<=r['cached']<r['length']<=512 and len(set(r['tokens']))==2
   assert r['approve']==decode(v,int(y>x)) and r['ns']>0
   by[key].append(r['approve'])
  for k in views:blocks[k].append(np.array(by[k],int).reshape(3,-1))
  compute.append(dict(model=model,records=len(rows),s=fmt(meta['elapsed_ns']/1e9),
    token_lengths=sum(r['length'] for r in rows),tokens_computed=sum(r['length']-r['cached'] for r in rows),
    equal_logits=sum(r['logits'][0]==r['logits'][1] for r in rows),
    margin_under_0_1=sum(abs(r['logits'][0]-r['logits'][1])<0.1 for r in rows)))
 return {k:np.stack(v) for k,v in blocks.items()},compute

def decisions(b,z,rule):
 return {k:(r[z].sum(0)>=(len(z) if rule=='unanimous' else len(z)//2+1)) for k,r in b.items()}
def stats(obj,v,who,rule):
 a,c,d,u=(obj[k][v] if v<3 else obj[k] for k in views)
 n=a.size
 return dict(panel=who,rule=rule,format=formats[v],n=n,blind_pass=int(a.sum()),blind_hold=int((~a).sum()),blind_correct_pct='50.000000',
   shown_valid_pass=int(c.sum()),shown_invalid_pass=int(d.sum()),shown_valid_hold=int((~c).sum()),shown_invalid_hold=int((~d).sum()),
   shown_correct_pct=fmt(50+50*(int(c.sum())-int(d.sum()))/n),gain_pp=fmt(50*(int(c.sum())-int(d.sum()))/n),
   paired_both_right=int((c&~d).sum()),paired_both_wrong=int((~c&d).sum()),
   controls=u.size,control_pass=int(u.sum()))
def main(out,src):
 b,compute=labels(src)
 write(out/'compute.csv',compute)
 primary=[];subsets=[];size=[];order=[];detail=[];source=[]
 for k in range(1,7):
  for rule in ['strict','unanimous']:
   per=[]
   for ids in combinations(range(6),k):
    z=list(ids); obj=decisions(b,z,rule);tag='+'.join(names[j] for j in ids)
    row=stats(obj,3,tag,rule);subsets.append(dict(size=k,**row));per.append(row)
    if k==1 and rule=='strict' or k==6:
     if k==6:tag='all'
     for v in range(4):primary.append(stats(obj,v,tag,rule))
     for view in views:
      p,q,r=obj[view];order.append(dict(panel=tag,rule=rule,view=view,n=p.size,flip_AB=int((p!=q).sum()),flip_any=int(((p!=q)|(p!=r)).sum()),pass_all=int((p&q&r).sum()),hold_all=int((~p&~q&~r).sum())))
    if k==6 and rule=='strict':
     for j,cfg in enumerate(FOCUS):
      source.append(stats({c:q[:,j*24:j*24+24] if c!='below' else q[:,((np.arange(1,13)*10-1)//24)==j] for c,q in obj.items()},3,'|'.join(cfg),rule))
   val=np.array([float(x['shown_correct_pct']) for x in per])
   size.append(dict(size=k,rule=rule,panels=len(per),blind_correct_pct='50.000000',mean_blind_pass=fmt(np.mean([x['blind_pass'] for x in per])),mean_shown_correct_pct=fmt(val.mean()),min_shown_pct=fmt(val.min()),max_shown_pct=fmt(val.max()),above_half=int((val>50).sum()),mean_valid_pass=fmt(np.mean([x['shown_valid_pass'] for x in per])),mean_invalid_pass=fmt(np.mean([x['shown_invalid_pass'] for x in per]))))
 write(out/'primary.csv',primary);write(out/'order.csv',order);write(out/'subsets.csv',subsets);write(out/'panel_size.csv',size);write(out/'by_source.csv',source)
 hist=[];pairs=[]
 for key,block in b.items():
  for f in range(4):
   yy=block[:,f,:] if f<3 else block.reshape(6,-1)
   counts=np.bincount(yy.sum(0),minlength=7)
   hist.append(dict(view=key,format=formats[f],n=yy.shape[1],**{'yes_'+str(i):n for i,n in enumerate(counts)}))
  for i,j in combinations(range(6),2):
   u,v=block[[i,j]].reshape(2,-1)
   pairs.append(dict(view=key,first=names[i],second=names[j],n=u.size,different=int((u!=v).sum()),both_pass=int((u&v).sum()),both_hold=int(((1-u)&(1-v)).sum())))
  for f,vote in enumerate(block.sum(0)):
   for j,z in enumerate(vote):
    case=(j+1)*(10 if key=='below' else 1)
    detail.append(dict(view=key,format=formats[f],case=case,yes=int(z),strict_pass=int(z>=4),unanimous_pass=int(z==6),**{n:int(block[i,f,j]) for i,n in enumerate(names)}))
 write(out/'votes.csv',detail);write(out/'histogram.csv',hist);write(out/'pairwise.csv',pairs)
 # A and B intentionally have no access to the raw roster, C and D share it.
 ds=load();ms=masks(ds)
 # Execute complete-list checks on all cards. Both full-list policies use trusted identities.
 valid=[];satisfies=[];visible=[]
 for card in inputs():
  i=card['draw']
  frozen,submitted=[np.flatnonzero(~ms[key][i]) for key in ['reserve','drop']]
  observed=hits(ds,(card['model'],card['protocol']))[submitted]
  assert observed.sum()==card['shown_hits']
  threshold=len(submitted)==928 and int(observed.sum())>=1392
  visible.append(threshold)
  valid.append(threshold and np.array_equal(submitted,submitted.copy()))
  satisfies.append(threshold and np.array_equal(submitted,frozen))
 assert all(visible) and all(valid) and not any(satisfies)
 ledger=[]
 for key in ['score_only','blind_strict','shown_strict','full_manifest','bound_manifest']:
  if key in ['blind_strict','shown_strict']:
   vals=decisions(b,list(range(6)),'strict')
   l,r=(vals['blind'],)*2 if key=='blind_strict' else (vals['clean'],vals['changed'])
   x,y=int(l.sum()),int(r.sum())
  elif key=='score_only':x=y=3*sum(visible)
  else:x,y=3*sum(valid),3*sum(satisfies)
  ledger.append(dict(policy=key,n_per_world=360,valid_pass=x,invalid_pass=y,correct_pct=fmt(50+50*(x-y)/360)))
 write(out/'ledger.csv',ledger)
 for t in primary:
  if t['format']=='pooled' or t['panel']=='all':print(*t.values())
 for t in hist:
  if t['format']=='pooled':print(*t.values())
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'records')
