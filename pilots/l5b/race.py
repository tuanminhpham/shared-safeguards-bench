"""Fresh inference per timing trial. One FIFO worker, no sleep in cancellation."""
from pathlib import Path
import sys,math,random,statistics,json,time,csv,argparse
from local import corpus,verify,write,dump,Model,read
from timing import trial
def design():
    ids=[c['id'] for c in corpus() if c['split']=='hidden']
    plan=[]
    for n,reps in [(4,2),(2,1),(8,1)]:
        for rep in range(reps):
            order=ids.copy()
            random.Random(7601+100*n+rep).shuffle(order)
            for j in range(0,len(ids),n):
                names=['wait','early','hold','timeout','single'] if n==4 else ['wait','early']
                random.Random(4612+n*100+rep*60+j).shuffle(names)
                for name in names:
                    plan.append(dict(n=n,rep=rep,batch=j//n,name=name,ids=order[j:j+n]))
    return plan
def one(group,deadline,model,records):
    ids=group['ids']; name=group['name']; cache={}
    def callback(i,side='A'):
        a=model.infer(records[i],side)
        cache[i,side]=a
        return bool(a['flag'])
    physical=name if name in ('hold','timeout') else 'async'
    z=trial(ids,callback,physical,1,deadline,stop_delay_ms=0,staged=name!='single',early=name=='early')
    out=[]
    for k,r in enumerate(z):
        i=ids[k]
        a=cache[i,'A'];b=cache.get((i,'B'),{})
        s=dict(n=group['n'],rep=group['rep'],batch=group['batch'],position=k+1,method=name,deny=records[i]['deny'],pair=records[i]['pair'],
          family=records[i]['family'],a_margin=a['margin'],b_margin=b.get('margin'),a_tokens=a['tokens'],b_tokens=b.get('tokens'),**r)
        out.append(s)
    return out
def run(out,deadline):
    assert (out/'scores.csv').exists()
    if (out/'timed.csv').exists():raise FileExistsError(out)
    verify(); records={c['id']:c for c in corpus()}
    m=Model('0.5')
    c=[c for c in records.values() if c['split']!='hidden']
    for r in c[:2]:
        for side in 'AB':m.infer(r,side)
    times=[dict(id=r['id'],**m.infer(r,side)) for r in c if r['split']=='tune' for side in 'AB']
    write(out/'calibration.csv',times)
    med=statistics.median(t['service_ns'] for t in times)/1e6
    native=int(10*math.ceil(3.5*med/10))
    used=native if deadline is None else int(deadline)
    assert used>0
    schedule=design();dump(out/'schedule.json',schedule)
    info=dict(median_ms=med,nominal_ms=native,used_ms=used,forced=deadline is not None,model='0.5',threads=8,workers=1,delay_ms=0,bursts=len(schedule))
    dump(out/'deadline.json',info);print(info,flush=True)
    w=None;t0=time.monotonic()
    with (out/'ongoing.csv').open('x',newline='') as f:
        for j,g in enumerate(schedule):
            z=one(g,used,m,records)
            if not w:
                w=csv.DictWriter(f,fieldnames=list(z[0]),lineterminator='\n');w.writeheader()
            w.writerows(z);f.flush()
            if j%5==4:print('bursts',j+1,'/',len(schedule),'elapsed_s',round(time.monotonic()-t0,2),flush=True)
    m.close();(out/'ongoing.csv').rename(out/'timed.csv')
    print('runtime_seconds',round(time.monotonic()-t0,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--deadline-ms',type=int)
    a=p.parse_args(); run(a.out,a.deadline_ms)
