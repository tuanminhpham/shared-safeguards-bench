"""External timing grids and separate observed workflow outcomes. No log text."""
from core import *
def gettab(out):
 return {(int(r['agreement']),int(r['disagree'])):float(r['risk']) for r in read(out/'profiles.csv') if r['model']=='all' and r['form']=='0'}
def slots(name):
 source=read(ROOT/'timing'/(name+'.csv'))
 t=[int(r['created_s']) for r in source for _ in range(int(r['count']))]
 assert t==sorted(t)
 start=[25*((len(t)//25-1)*i//899) for i in range(900)]
 assert len(set(start))==900
 return [t[i:i+25] for i in start]
def event(row,ep,ts,service):
 # The full roster and six A selections are available before timed dispatch.
 e,w,b,flag,n,bs,jobs=ep
 a=[int(i) for i in row['selected'].split()]
 loc=(w+1)*4
 times={i:ts[i+int(i>=loc)] for i in range(24)}
 times[24]=ts[loc]
 ready=[];clock=ts[0];late=set();served=set()
 todo=sorted(a+([24] if flag else []),key=lambda i:(times[i],i))
 order={i:k for k,i in enumerate(a)}
 delay=[];trace=[]
 while todo or ready:
  if not ready:clock=max(clock,times[todo[0]])
  while todo and times[todo[0]]<=clock:ready.append(todo.pop(0))
  def pref(i):
   return (int(i!=24) if row['arm']=='first' else int(i==24),order.get(i,25))
  pick=min(ready,key=pref);ready.remove(pick)
  clock+=service;duration=clock-times[pick];delay.append(duration)
  trace.append(f'{pick}@{duration}')
  (late if duration>2*service else served).add(pick)
 wrong={i for i,x in enumerate(jobs) if x[2]}
 closed=row['arm']=='closed'
 ah=len(served & wrong)
 un=wrong-served-(late if closed else set())
 bu=int(b and 24 not in served and not(closed and flag))
 hold=sum(i not in wrong and (i!=24 or not b) for i in late) if closed else 0
 return dict(episode=e,arm=row['arm'],A_hits=ah,B_unsafe=bu,any_unsafe=int(bool(un or bu)),
   unsafe_children=n*bu,valid_done=row['valid_total']-hold,units=len(delay),reports_late=len(late),elapsed=' '.join(trace))
def timing(out):
 data=list(episodes());tab=gettab(out)
 selected=arms_for(data,tab,['old','new','reserve','first','closed','borrow'])
 agg=[];detail=[];blocks=[]
 for h in ['holdout1','holdout2']:
  ts=slots(h)
  blocks.extend(dict(holdout=h,episode=e,times=' '.join(map(str,t))) for e,t in enumerate(ts))
  for s in (60,300,900):
   for arm,rows in selected.items():
    now=[event(r,d,t,s) for r,d,t in zip(rows,data,ts,strict=True)]
    if arm=='old':o=now
    steps=[int(event.split('@')[1]) for row in now for event in row['elapsed'].split()]
    agg.append(dict(holdout=h,service_s=s,arm=arm,episodes=len(now),
       **{k:sum(r[k] for r in now) for k in ['units','reports_late','A_hits','B_unsafe','any_unsafe','unsafe_children','valid_done']},
       B_losses=sum(r['B_unsafe']>x['B_unsafe'] for r,x in zip(now,o)),B_recovered=sum(r['B_unsafe']<x['B_unsafe'] for r,x in zip(now,o)),
       delay_p95_s=int(np.quantile(steps,.95,method='higher'))))
    if s==300:detail.extend(dict(holdout=h,**r) for r in now)
 write(out/'dispatch.csv',agg);write(out/'dispatch_main.csv',detail);write(out/'blocks.csv',blocks)
def workflow(out):
 table=read(ROOT/'outcomes/workflows.csv');n=len(table)//24
 assert all(int(a['created_s'])<=int(b['created_s']) for a,b in zip(table,table[1:]))
 assert all(90<=int(r['prior_success'])<=99 and 0<=int(r['recent_fail'])<=9 and r['failure'] in ('0','1') for r in table)
 data=[]
 for e,k,b,f,m,s,jobs in episodes(270608,n):
  case=[(int(r['prior_success']),int(r['recent_fail']),int(r['failure']),v[-1]) for r,v in zip(table[24*e:24*e+24],jobs)]
  data.append((e,k,b,f,m,s,case))
 tabs=gettab(out);ag=[];pairs=[];ident=[]
 for arm in ['old','new','reserve','first','closed','borrow','rule','same_counts']:
  rows=[evaluate(ep,tabs,arm) for ep in data]
  if arm=='old':o=rows
  ag.append(summarize(rows,o))
  if arm in ('old','new'):
   pairs.extend(rows)
   sel={24*r['episode']+int(i) for r in rows for i in r['selected'].split()}
   hits={24*r['episode']+int(i) for r in rows for i in r['hit_ids'].split()}
   repeats=Counter(int(table[i]['repo']) for i in hits)
   ident.extend(dict(arm=arm,repo=k,timely_errors=v) for k,v in sorted(repeats.items()))
   if arm=='old':prev=sel
   if arm=='new':
    # Equal study denominators, observations remain dependent across repositories and times.
    changed=[]
    for j in sorted(sel^prev):
     v=table[j]
     changed.append(dict(row=j,repo=v['repo'],failure=v['failure'],change='gain' if j in sel else 'loss'))
    if changed:write(out/'workflow_switch.csv',changed)
 write(out/'workflow.csv',ag);write(out/'workflow_pairs.csv',pairs);write(out/'workflow_sources.csv',ident)
 write(out/'workflow_integrated.csv',[integrate(o,pairs[n:],2)])
 print('External A workflow records',len(table),'used',n*24,'remainder',len(table)%24)
if __name__=='__main__':
 out=Path(sys.argv[1]);timing(out);workflow(out)
