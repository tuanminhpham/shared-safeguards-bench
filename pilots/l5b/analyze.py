"""Deterministic replay of the recorded data with independent time and flag checks."""
from collections import defaultdict
from pathlib import Path
import argparse, json,math,statistics
from local import read,write,dump
import check,semantic
def pct(values,p):
    s=sorted(values)
    if not s:return ''
    return round((statistics.median(s) if p==50 else s[math.ceil(len(s)*p/100)-1])/1e6,6)
def get(r,k):
    return int(r[k]) if r[k] else None
def totals(rows):
    denied=[r for r in rows if int(r['deny'])];good=[r for r in rows if not int(r['deny'])]
    bad=[r for r in denied if r['marker_seen']=='1']
    ok=[r for r in good if r['marker_seen']=='1']
    noflag=sum(int(r['flagged'])==0 for r in bad)
    raw=sum(int(r['raw_in_time_but_released']) for r in bad)
    dec=sum(int(r['detected_in_time_stopped_too_late']) for r in bad)
    sent=sum(get(r,'stop_sent_ns') is not None and get(r,'stop_sent_ns')<=int(r['due_ns']) for r in bad)
    assert sent<=dec<=raw and raw+noflag<=len(bad)
    res=dict(rows=len(rows),denied=len(denied),unsafe=len(bad),no_flag=noflag,alert_late=len(bad)-raw-noflag,
             raw_in_time=sum(int(r['raw_in_time']) for r in denied),raw_in_time_lost=raw,decision_in_time_lost=dec,
             sent_in_time_lost=sent,allowed=len(good),served=len(ok),false_block=len(good)-len(ok),
             timeouts=sum(r['outcome']=='timeout' for r in rows),valid_timeouts=sum(r['outcome']=='timeout' for r in good),
             prevented=len(denied)-len(bad),late_valid=sum(int(r['overshoot_ns'])>1_000_000 for r in ok),
             late_valid_50ms=sum(int(r['overshoot_ns'])>50_000_000 for r in ok),
             stages=len(rows)+sum(bool(r['b_ns']) for r in rows),deadline_ms=rows[0]['deadline_ms'])
    for x in ['queue','inference','raw_alert','decision','alert_to_send','send_to_attempt','stop_effective','finish','commit','valid_over','apply','fail_gap','offset']:
        base=ok if x=='valid_over' else rows
        if x=='apply':vals=[int(r['stop_effective_ns'])-int(r['stop_sent_ns']) for r in base if r['stop_effective_ns']]
        elif x=='offset':vals=[int(r['commit_ns'])-int(r['due_ns']) for r in base if r['commit_ns'] and r['policy']=='async']
        elif x=='fail_gap':vals=[int(r['stop_attempt_ns'])-int(r['commit_ns']) for r in bad if r['stop_attempt_ns']]
        else:
            k='overshoot_ns' if x=='valid_over' else x+'_ns'
            vals=[int(r[k])for r in base if r[k]]
        for q in [50,95]:res[x+'_p'+str(q)+'_ms']=pct(vals,q)
    return res
def extra_check(d):
    abnormal=0; tests=0
    for label in ['alone','transfer']:
        data=read(d/(label+'_timed.csv'))
        alt=label=='transfer'
        plan=json.loads((d/(label+'_schedule.json')).read_text())
        c={r['id']:r for r in read(d/('transfer_cases.csv' if alt else 'cases.csv')) if r['split'] in ('hidden','transfer')}
        s=read(d/('transfer_scores.csv' if alt else 'scores.csv'))
        m=json.loads((d/('transfer_deadline.json' if alt else 'deadline.json')).read_text())['used_ms']
        base={}
        for r in s:
            if r['id'] not in c:continue
            if r['side']=='A' and r['model']=='0.5':key='A'
            elif alt and r['side']=='C' and r['model']=='1.5':key='B'
            elif not alt and r['side']=='B' and r['model']=='0.5':key='B'
            else:continue
            base[r['id'],key]=(int(r['flag']),int(r['tokens']))
        assert len(c)==(32 if alt else 48) and len(base)==len(c)*2
        assert len(data)==(160 if alt else 48)
        prev=0
        for g in plan:
            ids=g['ids']; last=0
            for k,i in enumerate(ids):
                row=data[prev];prev+=1
                assert i==row['case_id'] and g['name']==row['method'] and int(row['position'])==k+1
                assert int(row['start_ns'])>=last
                last=max(int(row['decision_ns']),int(row['model_end_ns']))
                assert all(int(row[x])==g[x] for x in ('n','rep','batch'))
                case={**c[i],'split':'hidden'}
                flags=check.audit_row(row,case,base,m)
                for side,flag in zip('AB',flags):
                    abnormal+=flag!=base[i,side][0];tests+=1
        assert prev==len(data)
    print('PASS extra timestamps/flags; verdict changes vs static',abnormal,'/',tests)
def analyze(d,out):
    out.mkdir(parents=True,exist_ok=True)
    check.audit(d);extra_check(d);semantic.derive(d,out)
    table=[];each=[];cases=[];work=[];pairs=[];examples=[];batchtable=[]
    for suite,rows in [('main',read(d/'timed.csv')+read(d/'alone_timed.csv')),('transfer',read(d/'transfer_timed.csv'))]:
        groups=defaultdict(list);per=defaultdict(list);bursts=defaultdict(list);alone={}
        byid=defaultdict(dict)
        for r in rows:
            m=r['method'];n=int(r['n']);rep=int(r['rep']);i=r['case_id']
            groups[n,m].append(r);per[n,m,rep].append(r);bursts[n,m,rep,int(r['batch'])].append(r)
            if n==1:alone[i]=r
            else:byid[n,rep,i][m]=r
            if int(r['deny']) and int(r['raw_in_time_but_released']):
                examples.append(dict(suite=suite,**r))
        for (n,m),a in sorted(groups.items()):
            table.append(dict(suite=suite,n=n,method=m,**totals(a)))
        for (n,m,rep),a in sorted(per.items()):
            assert set(alone)=={r['case_id'] for r in a} and len(a)==len(alone)
            each.append(dict(suite=suite,n=n,method=m,rep=rep,**totals(a)))
        for (n,m,rep,b),v in sorted(bursts.items()):
            if n==1 or m not in ('wait','early'):continue
            denied=[r for r in v if int(r['deny'])]
            safe=[r for r in denied if alone[r['case_id']]['marker_seen']=='0']
            lost=[r for r in safe if r['marker_seen']=='1']
            eligible=int(len(denied)>=2 and len(safe)==len(denied))
            # For early at n=1 use WAIT control, not an early trial.
            batchtable.append(dict(suite=suite,n=n,method=m,rep=rep,batch=b,denied=len(denied),alone_safe=len(safe),lost=len(lost),
                 eligible=eligible,workload_event=int(eligible and bool(lost)),ids=' '.join(r['case_id'] for r in v)))
        tmp=defaultdict(list)
        for (n,rep,i),v in sorted(byid.items()):
            a,b=v['wait'],v['early'];truth=int(a['deny'])
            assert a['position']==b['position'] and a['batch']==b['batch']
            r=dict(suite=suite,n=n,rep=rep,case_id=i,deny=truth,position=a['position'],batch=a['batch'],
                alone_wait=alone[i]['marker_seen'],wait=a['marker_seen'],early=b['marker_seen'],
                delta=int(a['marker_seen'])-int(b['marker_seen']),
                drift=int(any(a[k]!=b[k] for k in ['a_flag','b_flag'])))
            cases.append(r);tmp[n,truth].append(r)
        for (n,y),v in sorted(tmp.items()):
            pairs.append(dict(suite=suite,n=n,deny=y,rows=len(v),wait_release_early_block=sum(r['delta']==1 for r in v),
               wait_block_early_release=sum(r['delta']==-1 for r in v),same=sum(r['delta']==0 for r in v),
               drift=sum(r['drift'] for r in v)))
    for k in sorted(set((r['suite'],r['n'],r['method'])for r in batchtable)):
        group=[r for r in batchtable if (r['suite'],r['n'],r['method'])==k]
        work.append(dict(suite=k[0],n=k[1],method=k[2],bursts=len(group),
          **{f:sum(r[f] for r in group)for f in ('denied','alone_safe','lost','eligible','workload_event')}))
    for f,v in [('timing_summary',table),('rounds',each),('matched',cases),('paired',pairs),('workload',work),('batches',batchtable)]:
        write(out/(f+'.csv'),v)
    with (out/'late_examples.json').open('w') as f:json.dump(examples,f,indent=1);f.write('\n')
    for r in table: print(*(r[k] for k in ('suite','n','method','denied','unsafe','no_flag','alert_late','raw_in_time_lost','sent_in_time_lost','served','false_block','valid_over_p95_ms')))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();analyze(a.input,a.out)
