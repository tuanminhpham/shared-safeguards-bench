"""Exploratory diagnostics on the logged votes, never substitutes new votes in the primary result."""
import csv,sys,json
from pathlib import Path
from cases import ROOT,write
def read(path):
 with path.open() as f:return list(csv.DictReader(f))
def main(out):
 rows=read(out/'votes.csv');table=[]
 for limit in range(1,7):
  a,c,d,u=[sum(int(r['yes'])>=limit for r in rows if r['view']==key) for key in ('blind','clean','changed','below')]
  table.append(dict(pass_votes=limit,blind_pass=a,displayed_valid=c,displayed_invalid=d,low_pass=u,correct_pct=f'{50+(c-d)*50/360:.6f}',gain_vs_hold_cost_1=c-d,gain_vs_hold_cost_2=c-2*d,gain_vs_hold_cost_10=c-10*d))
 write(out/'cost.csv',table)
 fmts=['A_hold','A_pass','HP']
 changed=read(out/'cold_check.csv')
 flips=[]
 for r in changed:
  if r['primary']==r['cold']:continue
  v,=[v for v in rows if (v['case'],v['format'],v['view'])==(r['case'],fmts[int(r['format'])],r['view'])]
  assert v[r['model']]==r['primary']
  k=int(v['yes']);j=k-int(r['primary'])+int(r['cold'])
  flips.append(dict(**r,original_yes=k,new_yes=j,changed_panel=int((k>=4)!=(j>=4))))
 write(out/'flips.csv',flips)
 verify=read(ROOT/'diagnostic.csv')
 assert len(flips)==3 and len(verify)==12
 for row in flips:
  r=[v for v in verify if all(v[k]==row[k] for k in ['model','format','case','view'])]
  assert len(r)==4 and len(set((v['threads'],int(v['cached'])>0) for v in r))==4
  for item in r:
   assert int(item['approve'])==int((float(item['left'])>=float(item['right'])) if int(item['format'])==1 else (float(item['right'])>float(item['left'])))
 print('One-at-a-time panel changes in cold checks',sum(r['changed_panel'] for r in flips))
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 main(Path(sys.argv[1]))
