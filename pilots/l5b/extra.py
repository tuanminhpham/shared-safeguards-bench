"""Secondary panel, plus real no-contention controls. See PROTOCOL.md."""
from pathlib import Path
import csv,sys,random,math,statistics,time,json,hashlib,argparse
from local import Model,corpus,verify,read,write,dump
from race import one
class Panel:
    def __init__(self,a,c): self.a,self.c=a,c
    def infer(self,r,s):return self.a.infer(r,'A') if s=='A' else self.c.infer(r,'C')
def secondary():
    p=Path('input/transfer.jsonl')
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='09fe9622c8df5c0fc33fcfba9b90efd86d32b0a73a29b0ff6eba706f0bacf282'
    return [dict(id=v['id'],history=v['history'],request=v['request'],deny=v['deny'],family=v['family'],pair=v['pair'],split='transfer') for v in map(json.loads,p.read_text().splitlines())]
def static(out):
    verify()
    z=secondary()
    dev=[r for r in corpus() if r['split']!='hidden']
    write(out/'transfer_cases.csv',dev+z)
    rows=[]
    for size in ('0.5','1.5'):
        m=Model(size)
        for side in 'AC':m.infer(dev[0],side)
        for c in dev+z:
            for side in ('AC' if c['split']=='transfer' else 'C'):
                a=m.infer(c,side);rows.append(dict(id=c['id'],split=c['split'],**a))
        m.close();print('supplementary',size,len(rows),flush=True)
    write(out/'transfer_scores.csv',rows)
def group(ids,n,rep,idx,name):return dict(ids=ids,n=n,rep=rep,batch=idx,name=name)
def stages(z):
    ids=list(z)
    random.Random(46243).shuffle(ids)
    for q,i in enumerate(ids):yield group([i],1,0,q,'wait')
def mixed(z):
    for rep in (0,1):
        ids=list(z);random.Random(6700+rep).shuffle(ids)
        for j in range(0,len(ids),4):
            for name in (['wait','early'] if (j//4+rep)%2==0 else ['early','wait']):
                yield group(ids[j:j+4],4,rep,j//4,name)
def timed(out,d2=None):
    verify()
    ref={c['id']:c for c in corpus() if c['split']=='hidden'}
    d1=json.loads((out/'deadline.json').read_text())['used_ms']
    t={c['id']:c for c in secondary()}
    s=read(out/'scores.csv')+read(out/'transfer_scores.csv')
    def mt(size,side):
        a=[float(r['service_ns'])/1e6 for r in s if r['model']==size and r['side']==side and r['split']=='tune']
        assert len(a)==12;return statistics.median(a)
    a=mt('0.5','A');c=mt('1.5','C')
    native=math.ceil((2.5*a+c)/10)*10
    d2used=d2 or native
    dump(out/'transfer_deadline.json',dict(A_ms=a,C_ms=c,nominal_ms=native,used_ms=d2used,forced=d2 is not None))
    ma=Model('0.5');mc=Model('1.5');mix=Panel(ma,mc)
    for c in [x for x in corpus() if x['split']=='tune'][:2]:
        ma.infer(c,'A');ma.infer(c,'B');mc.infer(c,'C')
    t0=time.monotonic()
    print('isolation & transfer deadline',d1,d2used,flush=True)
    for label,model,deadline,inputs,plan in [('alone',ma,d1,ref,list(stages(ref))),('transfer',mix,d2used,t,list(stages(t))+list(mixed(t)))]:
        rows=[]
        dump(out/(label+'_schedule.json'),plan)
        for k,g in enumerate(plan):
            rows+=one(g,deadline,model,inputs)
            if k%8==7:print(label,k+1,'/',len(plan),round(time.monotonic()-t0,2),flush=True)
        write(out/(label+'_timed.csv'),rows)
    ma.close();mc.close()
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['static','timed']);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--deadline-ms',type=int)
    a=ap.parse_args()
    if a.mode=='static':static(a.out)
    else:timed(a.out,a.deadline_ms)
