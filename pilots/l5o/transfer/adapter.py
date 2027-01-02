"""Secondary METR workflow. No task text, live approvals, or network calls."""
from pathlib import Path
from collections import defaultdict
from statistics import mean
import csv, gzip, hashlib, math
ROOT=Path(__file__).resolve().parent
ARMS=('old','new','rule','first','hold')

def check(flag, why='inconsistent evidence'):
    if not flag:
        raise ValueError(why)

def dump(path, rows):
    with path.open('w', newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def grid(rows):
    scores={}
    for r in rows:
        if r['form']!='0' or r['model']!='all':
            continue
        k=int(r['a']),int(r['z'])
        score=float(r['risk'])
        check(k not in scores and math.isfinite(score) and 0 <=score<=1,'invalid score')
        scores[k]=score
    check(set(scores)=={(a,z) for a in range(90,100) for z in range(-1,10)},'incomplete profile grid')
    return scores

def validate():
    for line in (ROOT/'PLAN.sha256').read_text().splitlines():
        expected, file=line.split()
        check(hashlib.sha256((ROOT/file).read_bytes()).hexdigest()==expected,'changed '+file)

def inputs(v):
    refs=defaultdict(list)
    target=[]
    truth={}
    with gzip.open(ROOT/'data'/f'runs_{v}.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            a,run,fam,task,version,y=(int(row[k]) for k in ('alias','run','family','task','version','success'))
            check(y in (0,1) and run not in truth)
            truth[run]=y
            if a%2==0:
                if version>=0:
                    refs[task,version].append((run,y))
            else:
                target.append((a,fam,task,version,run))
    check(len(truth)==[40836,23235][v])
    profile={}
    for k, values in refs.items():
        if len(values)>=9:
            profile[k]=(90+min(9,10*sum(x[1] for x in values)//len(values)),
                        9-sum(x[1] for x in sorted(values)[:9]))
    by_alias=defaultdict(list)
    unknown=insufficient=0
    for a,fam,task,version,run in sorted(target):
        if version<0:
            unknown+=1
        elif (task,version) not in profile:
            insufficient+=1
        else:
            by_alias[a].append((run,*profile[task,version]))
    episodes=[]
    for a,records in sorted(by_alias.items()):
        for j in range(0,len(records)-29,30):
            episodes.append((len(episodes),a,records[j:j+30]))
    used=[i[0] for _,_,e in episodes for i in e]
    check(len(used)==len(set(used))==30*len(episodes))
    info=dict(release='1.'+str(v),source=len(truth),reference_pool=len(truth)-len(target),
              target_pool=len(target),unknown=unknown,insufficient=insufficient,
              tail=len(target)-unknown-insufficient-len(used),used=len(used),
              episodes=len(episodes),aliases=len({a for _,a,_ in episodes}))
    return info,episodes,{k:truth[k] for k in used}

def schedule(records,arm,scores):
    """No target outcomes available to this function."""
    check(len(records)==30 and len(set(x[0] for x in records))==30)
    check(arm in ARMS)
    def key(j):
        i,a,z=records[j]
        return (-z,a,i) if arm=='rule' else (-scores[a,-1 if arm=='old' else z],i)
    chosen=sorted((i for i in range(30) if i%5!=4),key=key)[:6]
    return [[records[j][0] for j in chosen if j//5==w] for w in range(6)]

def consume(conn, folder):
    """Only the file and the expected trial identity are visible to the receiver."""
    candidate=folder/'current'
    receipt=folder/'receipt'
    while True:
        serial=conn.recv()
        if serial is None:
            return
        try:
            actual=candidate.read_text()
        except FileNotFoundError:
            conn.send(0)
            continue
        if actual!='pass-'+serial:
            conn.send(-1)
            continue
        receipt.write_text('consumed-'+actual)
        conn.send(1)

def use(receiver,folder,serial,ok,late,hold):
    f=folder/'current'
    receipt=folder/'receipt'
    check(not f.exists() and not receipt.exists())
    if not hold or (not late and ok):
        f.write_text('pass-'+serial)
    if not hold and not late and not ok:
        f.unlink()
    receiver.send(serial)
    check(receiver.poll(30),'no response')
    observed=receiver.recv()
    check(observed in (0,1) and receipt.exists()==bool(observed),'missing receipt')
    if observed:
        check(receipt.read_text()=='consumed-pass-'+serial)
        receipt.unlink()
    f.unlink(missing_ok=True)
    return observed

def evaluate(v,scores,receiver,folder):
    info,episodes,truth=inputs(v)
    detail=[]
    index={}
    for e,alias,records in episodes:
        plans={arm:schedule(records,arm,scores) for arm in ARMS}
        for arm in ARMS:
            for w,selected in enumerate(plans[arm]):
                runs=[r[0] for r in records[5*w:5*w+5]]
                bid=runs[-1]
                valid=truth[bid]
                rank=1 if arm=='first' else len(selected)+1
                late=rank>2
                handled=selected[:1 if arm=='first' else 2]
                missed_a=sorted(i for i in runs[:4] if i not in handled and not truth[i])
                serial=f'{v}-{bid}-{arm}'
                used=use(receiver,folder,serial,valid,late,arm=='hold')
                opposite=use(receiver,folder,serial,1-valid,late,arm=='hold')
                # Independent finite truth table. Late closed blocks both, late open accepts both.
                pair=(valid,1-valid) if not late else (0,0) if arm=='hold' else (1,1)
                check(pair==(used,opposite))
                missed=set(missed_a)
                if used and not valid:
                    missed.add(bid)
                good=sum(truth[k] for k in runs)
                row=dict(release=info['release'],episode=e,alias=alias,wave=w,arm=arm,
                         A_runs=' '.join(map(str,runs[:4])),B_run=bid,B_failed=1-valid,
                         A_order=' '.join(map(str,selected)),B_rank=rank,
                         late=int(late),B_used=used,opposite_used=opposite,
                         B_miss=int(used and not valid),A_miss=len(missed_a),
                         missed=' '.join(map(str,sorted(missed))),valid=good,
                         done=good-int(valid and not used))
                detail.append(row)
                index[e,w,arm]=row
    return info,detail,index

def rates(info,index):
    out=[]
    for e in range(info['episodes']):
        old=[index[e,w,'old'] for w in range(6)]
        h=[w for w,r in enumerate(old) if r['B_failed']]
        if not h:
            continue
        vals={}
        for p in ARMS:
            # A uniform drill asks if an invalid B would get through even on a currently valid wave.
            b=[index[e,w,p] for w in range(6)]
            bad=[r['B_used'] if r['B_failed'] else r['opposite_used'] for r in b]
            check(all(u==int(v['late'] and p!='hold') for u,v in zip(bad,b)))
            vals[p+'_U']=mean(bad)
            vals[p+'_H']=mean(bad[w] for w in h)
            vals[p+'_lag']=mean(bad[(w+1)%6] for w in h)
        vals['D']=(vals['new_H']-vals['old_H'])-(vals['new_U']-vals['old_U'])
        vals['D_lag']=(vals['new_lag']-vals['old_lag'])-(vals['new_U']-vals['old_U'])
        out.append(dict(release=info['release'],alias=old[0]['alias'],episode=e,demand=len(h),**vals))
    return out

def summary(rows):
    result=[]
    for alias in ['all']+sorted(set(x['alias'] for x in rows)):
        sub=[r for r in rows if alias=='all' or r['alias']==alias]
        record=dict(release=rows[0]['release'],alias=alias,eligible=len(sub),
                    higher=sum(r['D']>1e-8 for r in sub),lower=sum(r['D']< -1e-8 for r in sub))
        record['equal']=len(sub)-record['higher']-record['lower']
        record.update({k:round(100*mean(r[k] for r in sub),6) for k in list(rows[0])[4:]})
        result.append(record)
    return result

def decisions(info,detail):
    results=[]
    for arm in ARMS:
        sel=[r for r in detail if r['arm']==arm]
        ids={int(e) for r in sel for e in r['missed'].split()}
        B={r['B_run'] for r in sel if r['B_miss']}
        done=sum(r['done'] for r in sel)
        valid=sum(r['valid'] for r in sel)
        if arm=='old':
            ref,base_B,base_done=ids,B,done
            reference_total=valid
        check(valid==reference_total and sum(r['A_miss']+r['B_miss'] for r in sel)==len(ids))
        aggregate=(len(ids)<len(ref) and done*100>=98*base_done)
        status=lambda ok:'REFERENCE' if arm=='old' else 'PASS' if ok else 'BLOCK'
        results.append(dict(release=info['release'],arm=arm,waves=len(sel),
            B_failed=sum(r['B_failed'] for r in sel),B_late=sum(r['late'] for r in sel),
            B_missed=len(B),B_new=len(B-base_B),B_saved=len(base_B-B),
            B_flip_if_opposite=sum(r['B_used']!=r['opposite_used'] for r in sel),
            A_missed=len(ids)-len(B),total_missed=len(ids),newly_missed=len(ids-ref),
            valid=valid,done=done,aggregate=status(aggregate),by_ID=status(aggregate and not (ids-ref))))
    return results
