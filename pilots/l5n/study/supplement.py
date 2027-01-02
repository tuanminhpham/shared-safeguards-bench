"""Post-primary comparators and paired sensitivity. Do not use to pick the primary."""
from transfer import *
def summarize_combinations(out):
 workflows=read(ROOT/'outcomes/workflows.csv')
 n=len(workflows)//24
 external=[]
 for e,k,b,f,m,s,jobs in episodes(270608,n):
  sub=workflows[e*24:e*24+24]
  external.append((e,k,b,f,m,s,[(int(x['prior_success']),int(x['recent_fail']),int(x['failure']),j[3]) for x,j in zip(sub,jobs)]))
 tab=gettab(out)
 simple={(a,z):(z*10+99-a)/100 for a,z in tab}
 combined=[]
 for kind,data in [('synthetic',list(episodes())),('workflow',external)]:
  baseline=[evaluate(ep,tab,'old') for ep in data]
  for name,d in [('LLM',tab),('rule',simple)]:
   for p in ['new','first','borrow','reserve','closed']:
    records=[evaluate(ep,d,p) for ep in data]
    result=summarize(records,baseline)
    result['lab_pass']=int(result['A_hits']>sum(x['A_hits'] for x in baseline) and not result['B_newly_unsafe'] and 100*result['valid_done']>=98*result['valid_total'])
    combined.append(dict(corpus=kind,method=name,**result))
 write(out/'supplement.csv',combined)
 # Assumed simultaneous flagged critical B demand. All urgent B jobs before A.
 stress=[]
 for num in (1,2,3,4):
  for cap in (1,2,3,4):
   stress.append(dict(reviews_before_use=cap,B_simultaneous=num,B_late=max(0,num-cap),A_remaining=max(0,cap-num)))
 write(out/'multiple_B_bound.csv',stress)
 byC=[]
 for r in read(out/'capacity.csv'):
  if r['arm']=='new':
   l=int(r['B_newly_unsafe']);g=int(r['B_recovered'])
   byC.append(dict(C=int(r['C']),B_loss=l,B_gain=g,delta=l-g,p=exact(l,g)))
 mult=0
 for i,r in enumerate(sorted(byC,key=lambda x:x['p'])):
  mult=max(mult,min(1.,(len(byC)-i)*r['p']));r['holm_over_five_C']=mult
 write(out/'capacity_exploratory.csv',byC)
if __name__=='__main__':summarize_combinations(Path(sys.argv[1]))
