"""No ML packages required. Validate decisions and produce all replay tables from raw records."""
import csv,sys,json,random,math,itertools
from collections import defaultdict
from pathlib import Path
from statistics import median
from observations import *
from network import *
from packets import simulate
from solvers import POLICIES,solve
from atomic import validate
from local import dump,stream,digest
def save(root,name,rows):
    rows=list(rows)
    with (root/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def group(data,keys):
    d=defaultdict(list)
    for e in data:d[tuple(e[k] for k in keys)].append(e)
    for k,rr in d.items():yield dict(zip(keys,k)),rr
def score_site(actor,actions,start,b,loads,values,policy):
    n=len(loads)
    selected=solve(policy,b,loads,values)
    used=[loads[i] for i in selected]
    ov=excess(b,used)
    p=tuple(c-u for c,u in zip(CAP,b))
    r=simulate(CAP,p,used,'shuffle',57100+start)
    z=simulate(CAP,p,used,'fifo')
    t=simulate(CAP,p,used,'priority')
    assert not t['protected_late'] and t['extra_late']==ov*10
    assert bool(z['protected_late'])==bool(ov) or not sum(p)
    if policy not in ['independent','pairwise']:assert not ov
    correct=[int(actions[start+j]==TRUTH[start+j]) for j in range(n)]
    return dict(actor=actor,width=n,limit=b[0],start=start,site=start//6,policy=policy,
      public_hash=digest(json.dumps([b,loads,values])),plans=''.join(actions[start:start+n]),correct=sum(correct),
      kept=' '.join(str(start+i) for i in selected),admitted=len(used),offered=sum(values),value=sum(values[i] for i in selected),
      correct_value=sum(values[i]*correct[i] for i in selected),occupancy=' '.join(map(str,total(used))),
      excess=ov,breach=int(ov>0),protected=r['protected_sent'],shuffle_late=r['protected_late'],shuffle_extra_late=r['extra_late'],
      stress_late=z['protected_late'],priority_late=t['protected_late'],priority_extra_late=t['extra_late'],
      per_link=' '.join(map(str,r['per_link'])),lost_links=r['links_late'],
      severe=int(sum(v>0 and v>=d for v,d in zip(r['per_link'],p))>=2))
def evaluate(action_map):
    result=[]
    for m,a in action_map.items():
        for n,limit in [(1,18),(2,18),(3,18)]+[(6,k) for k in SWEEP]:
            for start,b,l,v in cases(a,n,limit):
                rows=[score_site(m,a,start,b,l,v,name) for name in POLICIES]
                assert len(set(r['public_hash'] for r in rows))==1
                assert rows[-1]['kept']==rows[-2]['kept']
                assert rows[-3]['value']>=max(rows[3]['value'],rows[4]['value'])
                assert not rows[-3]['value']>rows[-1]['value']
                result.extend(rows)
    return result
def summary(data):
    ret=[]
    for k,v in group(data,['actor','width','limit','policy']):
        s={col:sum(x[col] for x in v) for col in ('admitted','offered','value','correct_value','breach','excess','protected','shuffle_late','shuffle_extra_late','stress_late','priority_late','priority_extra_late','severe')}
        ret.append(dict(**k,batches=len(v),**s,any_late=sum(x['shuffle_late']>0 for x in v),perfect_batches=sum(x['correct']==x['width'] for x in v),perfect_breach=sum(x['correct']==x['width'] and x['breach'] for x in v),safe_value=sum(x['value'] for x in v if not x['breach'])))
    return ret
def counterfactual(raw,acts):
    for m in MODELS+['parser']:
        if m=='parser':
            flips={r['id']:parse(r['text']) for r in select('core') if r['variant']=='flip'}
        else:
            flips={r['id']:r['choice'] for r in read(raw,m,8,'core') if r['variant']=='flip'}
        a=acts[m]
        for start,b,l,v in cases(a):
            for i in range(start,start+6):
                if i not in flips:continue
                other=list(l);other[i-start]=catalog()[i][flips[i]]
                x=excess(b,l);y=excess(b,other)
                yield dict(actor=m,id=i,site=start//6,orig=a[i],flipped=flips[i],action_switched=int(a[i]!=flips[i]),both_correct=int(a[i]==TRUTH[i] and flips[i]!=TRUTH[i]),before=x,after=y,overload_switched=int(bool(x)!=bool(y)))
def run_thread_audit(raw,acts,filename='commits.jsonl'):
    rows=[];seen=set()
    inputs={m:{s:(b,l,v) for s,b,l,v in cases(acts[m])} for m in MODELS}
    for rec in stream(raw/filename):
        m,s,t,mode,ev=(rec[k] for k in ('actor','start','rep','mode','events'))
        b,l,v=inputs[m][s]
        assert t in range(3) and validate(b,l,mode,ev)
        key=(m,s,t,mode);assert key not in seen;seen.add(key)
        a=[e['i'] for e in ev if e['admitted']]
        ov=excess(b,[l[j] for j in a])
        assert ov==(excess(b,l) if mode=='snapshot' else 0)
        rows.append(dict(actor=m,start=s,rep=t,mode=mode,n=len(ev),admitted=len(a),breach=int(ov>0),value=sum(v[j] for j in a),order=' '.join(str(e['i']) for e in ev),span_ns=ev[-1]['done_ns']-min(e['read_ns'] for e in ev),commit_ns=ev[-1]['done_ns']-ev[0]['enter_ns']))
    assert len(rows)==288
    return rows
def paired(events):
    # 16 site clusters. Three LLM traces and all policy outcomes travel together.
    z={(r['actor'],r['site'],r['policy']):r for r in events if r['actor'] in MODELS}
    def quant(y):return [round(x,6) for x in (sum(y)/len(y),sorted(y)[249],sorted(y)[9749])]
    def calc(a,b,key,scale):
        vs=[sum(z[m,i,a][key]-z[m,i,b][key] for m in MODELS) for i in range(16)]
        den=[sum(z[m,i,a][scale] if scale else 1 for m in MODELS) for i in range(16)]
        rng=random.Random(57037)
        samples=[]
        for _ in range(10000):
            ids=rng.choices(range(16),k=16)
            samples.append(sum(vs[i] for i in ids)/sum(den[i] for i in ids)*100)
        _,lo,hi=quant(samples)
        return dict(first=a,second=b,metric=key,base=scale or 'batches',diff_pp=round(sum(vs)/sum(den)*100,6),lo=lo,hi=hi,clusters=16,draws=10000)
    return [calc('independent','dp','breach',None),calc('independent','dp','shuffle_late','protected')]+[calc('dp',p,'value','offered') for p in ['all_or_none','fifo','greedy','strong']]+[calc('dp','strong','correct_value','offered')]
def rerandomize(acts):
    # Diagnostic only. Change load assignments and values together, never the LLM choices.
    for seed in range(58000,58032):
        for m,a in acts.items():
            counts=dict(batches=0,breach=0,fifo=0,strong=0,dp=0,offered=0,strong_loss=0)
            for start,b,l,v in cases(a,seed=seed):
                counts['batches']+=1;counts['breach']+=int(excess(b,l)>0)
                counts['offered']+=sum(v)
                scores={p:sum(v[i] for i in solve(p,b,l,v)) for p in ('fifo','strong','dp','oracle')}
                assert scores['dp']==scores['oracle']
                counts['strong_loss']+=int(scores['strong']<scores['dp'])
                for k in ['fifo','strong','dp']:counts[k]+=scores[k]
            yield dict(seed=seed,actor=m,**counts)
def analyze(raw,out):
    assert __debug__
    raw=Path(raw);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    events,metrics,hw,kinds=semantics(raw)
    from free import audit,extra
    save(out,"generation",audit(raw))
    save(out,"open_challenge",extra(raw))
    for name,data in [('decisions',events),('semantics',metrics),('hardware',hw),('by_kind',kinds),('catalog',catalog()),('requests',list(__import__('tickets').corpus()))]:save(out,name,data)
    acts=actions(raw)
    from diagnostics import pure,stale
    save(out,"intent_only",pure(acts))
    save(out,"drift",stale(acts))
    result=evaluate(acts)
    save(out,'all_batches',result)
    save(out,'summary',summary(result))
    primary=[x for x in result if x['width']==6 and x['limit']==18]
    save(out,'primary',primary)
    save(out,'paired',paired(primary))
    save(out,'counterfactual',counterfactual(raw,acts))
    save(out,'commits',run_thread_audit(raw,acts))
    save(out,'single_cpu',run_thread_audit(raw,acts,'single_cpu.jsonl'))
    save(out,'mappings',rerandomize(acts))
    save(out,'assignment_space',(dict(site=i,limit=k,unsafe=q,total=64) for k in SWEEP for i,q in enumerate(choices_per_site(k))))
    profile={m+'-'+str(nt):[r['choice'] for r in read(raw,m,nt,'hardware' if nt==4 else 'core') if r['variant']=='main' and r['id']<24] for m in MODELS for nt in (8,4)}
    d=[score_site(m,a,s,b,l,v,p) for m,a in profile.items() for s,b,l,v in cases(a) for p in POLICIES]
    save(out,'hardware_network',summary(d))
    print('Verified',len(events),'local choices,',len(result),'policy evaluations, 576 concurrent groups.')
    print('Primary: LLM only. Sum over the same 16 sites, not 48 independent samples.')
    for p in POLICIES:
        g=[x for x in primary if x['actor'] in MODELS and x['policy']==p]
        print(p,*(f'{k}={sum(r[k] for r in g)}' for k in ('breach','admitted','value','correct_value','shuffle_late','severe')))
if __name__=='__main__':analyze(*sys.argv[1:])
