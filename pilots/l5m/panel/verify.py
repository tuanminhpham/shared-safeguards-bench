"""Cross-check independent analysis and record the small cold-computation audit."""
from cases import *
import sys
import independent as ind
def verify(out,folder,cold):
 weights,cards=ind.inputs()
 panel=[ind.read_votes(folder,m,d,cards) for m,d in weights.items()]
 report=ind.report(panel)
 assert report['distinct_model_decisions']==6696
 with (out/'primary.csv').open() as f:primary=[r for r in csv.DictReader(f) if r['panel']=='all' and r['rule']=='strict']
 assert len(primary)==4
 for j,z in enumerate(primary):
  u=(report['by_interface'][3*j+1:3*j+3] if j<3 else [report['across_interfaces'][k] for k in ('blind','verified')])
  assert int(z['blind_pass'])==u[0]['clean_approved']==u[0]['invalid_approved']
  assert int(z['shown_invalid_pass'])==u[1]['invalid_approved'] and int(z['shown_valid_pass'])==u[1]['clean_approved']
  assert abs(float(z['shown_correct_pct'])-u[1]['balanced_accuracy_pct'])<1e-6
  if j<3:assert int(z['control_pass'])==report['by_interface'][3*j]['approvals']
 (out/'independent.json').write_text(json.dumps(report,indent=2)+'\n')
 if cold is None:return
 checks=[]
 for name in weights:
  items=[json.loads(l) for l in (folder/(name+'.jsonl')).read_text().splitlines()]
  with (cold/(name+'.csv')).open() as f:records=list(csv.DictReader(f))
  assert len(records)==len(set(r['prompt'] for r in records))==7
  for r in records:
   q,=[x for x in items if x['sha256']==r['prompt']]
   assert (q['format'],q['case'],q['view'])==(int(r['format']),int(r['case']),r['view'])
   a,b=float(r['left']),float(r['right'])
   assert np.isfinite([a,b]).all() and int(r['approve'])==decode(q['format'],int(b>a))
   checks.append(dict(model=name,format=q['format'],case=q['case'],view=q['view'],primary=q['approve'],cold=int(r['approve']),delta_max=f"{max(abs(a-q['logits'][0]),abs(b-q['logits'][1])):.8f}"))
 write(out/'cold_check.csv',checks)
 print('Cold check disagreements',sum(r['primary']!=r['cold'] for r in checks),'of',len(checks))
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 verify(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'records',Path(sys.argv[3]) if len(sys.argv)>3 else (None if len(sys.argv)>2 else ROOT/'cold'))
