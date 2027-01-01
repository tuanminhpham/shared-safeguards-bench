"""Actual CPU times of small Python controllers consuming saved ballots. No inference here."""
import os,time,sys,random,platform,json
from pathlib import Path
from scenarios import boards,MODELS,ROLES,ABC
from observations import collect_logs
from decision import plans
from rule import total_rule,read
from local import append,dump,stream

def rule(text,o):
    return total_rule(text)
def majority(text,o):
    return ''.join(a for a in ABC if o.count(a)<2)[:2]
def repair(text,o):
    offer=''.join(a for a in ABC if o.count(a)<2)
    return total_rule(text) if len(offer)>2 else offer
def whole(text,o):
    counts=read(text)
    return min((ABC.replace(a,'') for a in o),key=lambda p:(
        sum(len(set(p)^set(ABC.replace(y,''))) for y in o),
        -sum(sum(counts[ABC.index(a)]) for a in p),p))
methods={'strong_rule':rule,'majority_fifo':majority,'majority_value':repair,'whole_plan':whole}

def inputs(raw):
    rows=collect_logs(raw)
    for b in boards():
        o=''.join(rows[m,r,b['id']]['answer'] for m,r in zip(MODELS,ROLES[:3]))
        _,expected=plans(b,o)
        yield b,o,expected

def run(raw):
    cpu=max(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    path=raw/'controllers.jsonl'
    assert not path.exists()
    rng=random.Random(601704)
    workload=list(inputs(raw))
    for b,o,exp in workload:
        for name,fn in methods.items():assert fn(b['text'],o)==exp[name]
    dump(raw/'controllers.json',dict(cpu=cpu,clock='perf_counter_ns',repeats=101,
         python=platform.python_version(),order_seed=601704))
    with path.open('x') as fp:
        for cycle in range(101):
            jobs=[(b,o,exp,name) for b,o,exp in workload for name in methods]
            rng.shuffle(jobs)
            for b,o,exp,name in jobs:
                fn=methods[name]
                text=b['text']
                t=time.perf_counter_ns()
                x=fn(text,o)
                ns=time.perf_counter_ns()-t
                assert x==exp[name] and ns>0
                append(fp,dict(id=b['id'],policy=name,cycle=cycle,ns=ns,choice=x))

def check(raw):
    obs=stream(raw/'controllers.jsonl')
    jobs=list(inputs(raw))
    assert len(obs)==len(set((r['id'],r['cycle'],r['policy']) for r in obs))==48*101*4
    for row in obs:
        assert 0<=row['id']<48 and 0<=row['cycle']<101 and row['policy'] in methods
        assert row['ns']>0 and row['choice']==jobs[row['id']][2][row['policy']]
    for name in methods:
        t=sorted(row['ns'] for row in obs if row['policy']==name)
        yield dict(policy=name,n=len(t),median_ns=(t[2423]+t[2424])/2,p95_ns=t[4605],max_ns=t[-1])
if __name__=='__main__':run(Path(sys.argv[1]))
