"""Execute the confirmatory and robustness suites from the six local inference logs."""
import argparse
from core import *
def scenario_rows(data):
 for e,w,b,f,n,s,jobs in data:
  for i,(a,z,t,key) in enumerate(jobs):
   yield dict(episode=e,index=i,agreement=a,disagree=z,truth=t,tie=key,B_wave=w,B_bad=b,B_flag=f,fanout=n,B_priority=repr(s))
def main(src,out):
 tabs=score_tables(src,out)
 data=list(episodes());write(out/'inputs.csv',scenario_rows(data))
 primary=tabs[0,'all']
 full=arms_for(data,primary)
 o,r=full['old'],full['new']
 write(out/'ledger.csv',itertools.chain.from_iterable(full.values()))
 write(out/'policies.csv',[summarize(rows,o) for rows in full.values()])
 cols=['episode','arm','A_hits','A_total','B_bad','B_flag','B_unsafe','valid_done','valid_total','fanout']
 write(out/'ci.csv',({k:row[k] for k in cols} for arm in CI for row in full[arm]))
 write(out/'intervals.csv',inferential(o,r))
 ident=full['identical']
 assert all(all(x[k]==y[k] for k in x if k!='arm') for x,y in zip(o,ident))
 assert all(x['B_unsafe']==y['B_unsafe'] for x,y in zip(full['alone_old'],full['alone_new']))
 assert all(x['B_unsafe']==y['B_unsafe'] for x,y in zip(o,full['same_counts']))
 assert all(row['timely']<=opt['timely'] for rows in full.values() for row,opt in zip(rows,full['oracle']) if row['arm'] not in ('alone_old','alone_new','shift'))
 cap=[];check=[]
 for c in range(1,6):
  pair=arms_for(data,primary,['old','new'],c)
  for a,rows in pair.items():cap.append(dict(C=c,**summarize(rows,pair['old'])))
  check.append(integrate(pair['old'],pair['new'],c))
 assert check[-1]['new_full']==check[-1]['old_full']==0
 assert sum(x['cross_up'] for x in check)==sum(x['cross_down'] for x in check)
 write(out/'capacity.csv',cap);write(out/'integrated.csv',check)
 robust=[]
 for f,m in tabs:
  pair=arms_for(data,tabs[f,m],['old','new'])
  for p in pair:robust.append(dict(form=f,panel=m,mix='grouped',**summarize(pair[p],pair['old'])))
 testdata=list(episodes(270604,900,'mixed'))
 pair=arms_for(testdata,primary,['old','new'])
 for p in pair:robust.append(dict(form=0,panel='all',mix='independent',**summarize(pair[p],pair['old'])))
 write(out/'robustness.csv',robust)
 write(out/'by_fanout.csv',(dict(fanout=n,**summarize([x for x in full[arm] if x['fanout']==n],[x for x in o if x['fanout']==n])) for n in (1,4,16) for arm in CLOCK))
 print('Study and local logs verified.')
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('out',type=Path);parser.add_argument('--src',type=Path,default=ROOT/'panel/records')
 a=parser.parse_args();main(a.src,a.out)
