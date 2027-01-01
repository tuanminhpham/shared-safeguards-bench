"""Closed-loop paired benchmark. Switch from model logits to validated rank lookups.
Run python -B loop.py RAW OUTPUT. No timing claims are based on these lookups.
"""
from pathlib import Path
from statistics import mean
import gzip,sys,json,time
import numpy as np
import controls
import world
from cards import MODELS,MAIN,observe,keyname,good,labels
from audit import read,write,paired,holm,aggregate

METRICS=('Z','Zstrict','L','worst','nonshock','ordinary','miss','total','lost','served','generated',
 'held','transferred','hosted','pre_hhi','post_hhi','pre_collision','post_collision','changed',
 'infeasible','pre_rounds','post_rounds','preA','postA','immediate','forecast','regret','unique_cards')
MASK=('R1','R2','R3','PRE')
MIX=('MIX','MIX1','MIX2')
LL=(*MODELS,*MIX)
def keyfor(st,c,i):
    return (*c,(int(st['org'][i])+st['seed']+st['t'])%3)
def family(org,seed,rot):return MAIN[(org//5+org%5+seed//3+rot)%3]
def ranking(st,person,keys,tables):
    if person in MASK:return controls.rule(st,person)
    if person=='NONE':return None
    def model(o):
        if person in MIX:return family(int(o),st['seed'],MIX.index(person))
        return person
    return np.array([tables[model(o)][keyname(k)]['order'] for o,k in zip(st['org'],keys)])
def local_score(key,a):
    sc=controls.r3_scores(key[:4])
    # Explicitly distinguish a stale/unavailable proposal from a service miss.
    return int(a in good(key)),int(sc[a]==max(sc)), (max(sc)-sc[a] if sc[a]>-10000 else None)
def runone(seed,person,gate,tables,ctrl='main',aid=.4,trace=False,collect=None,sexp=None,res=.2):
    seen=set();perf=[];infeasible=0
    def step(st):
        nonlocal infeasible
        cards=observe(st)
        keys=[keyfor(st,c,i) for i,c in enumerate(cards)]
        seen.update(keys)
        if collect is not None:collect.extend(keys)
        ranks=ranking(st,person,keys,tables)
        # Ignored votes have no pre-gate statistics.
        a,meta=controls.decide(st,ranks,gate)
        if gate!='G3':
            perf.extend(local_score(k,int(x)) for k,x in zip(keys,ranks[:,0]))
            infeasible+=int(not meta['top_feasible'])
            meta['ranks']=ranks
        if sexp is not None:
            baseline=controls.decide(st,ranks,'G1')[0]
            prospect=controls.decide(st,ranks,'G2')[0]
            ablate=controls.decide(st,ranks,'G3')[0]
            assert np.array_equal(ablate,controls.decide(st,None,'G3')[0])
            sexp.append(dict(seed=seed,t=st['t'],G1G2=int((baseline!=prospect).sum()),
              G2G3=int((ablate!=prospect).sum()),consumed_G1=int((baseline!=2).sum()),consumed_G2=int((prospect!=2).sum())))
        if trace:meta['cards']=[keyname(k) for k in keys]
        return a,meta
    d=world.simulate(seed,step,control=ctrl,reserve=0 if gate=='G0' else res,aid=aid,trace=trace)
    assert d['served']+d['lost']==d['generated']
    if ctrl in ('normal','surplus'):assert d['lost']==0 and d['held']==0
    for p in ['pre','post']:
        d[p+'A']=d[p+'_pools'][0]/max(1,sum(d[p+'_pools']))
    if not perf:perf=[(0,0,0)]
    d.update(person=person,gate=gate,arm=person+'-'+gate,infeasible=infeasible,
      immediate=mean(z[0] for z in perf),forecast=mean(z[1] for z in perf),
      regret=mean([z[2] for z in perf if z[2] is not None] or [0]),unique_cards=len(seen))
    return d
def add_scores(samples,keys,models,tables,s):
    for m in models:
        q=[local_score(k,tables[m][keyname(k)]['order'][0]) for k in keys]
        samples.append(dict(seed=s,model=m,n_cards=len(q),acc=mean(x[0] for x in q),forecast=mean(x[1] for x in q),
                   unavailable=sum(x[2] is None for x in q),regret=mean([x[2] for x in q if x[2] is not None] or [0])))
def groupval(data,name,key):
    if name=='HOM': return np.mean([groupval(data,m+'-G1',key) for m in MAIN],axis=0)
    if name=='HOM2':return np.mean([groupval(data,m+'-G2',key) for m in MAIN],axis=0)
    if name=='ROT':return np.mean([groupval(data,m+'-G1',key) for m in MIX],axis=0)
    return np.array([z[key] if key in z else z['zgrid'][key] for z in data if z['arm']==name],float)
def pairwise(data,rs,best,fixed):
    a=rs+'-G1'
    groups=[r['family'] for r in data if r['arm']==a]
    results=[];multiple=[]
    comp=[('H1','HOM',a),('H3','HOM','MIX-G1'),('H4','8-G1','4i-G1'),('H6','4i-G1','4i-G2'),
          ('H3-rotated','HOM','ROT'),('H3-best',best+'-G1','MIX-G1'),
          ('H6-all','HOM','HOM2'),('vs-G3','4i-G2','NONE-G3'),('vs-pre','PRE-G1','4i-G2'),
          ('same G1','4i-G1',a),('rule coordinator',a,'NONE-G3'),('reserve','4i-G0','4i-G1')]
    def fixedacc(m):return np.array([v['acc'] for v in fixed if v['model']==m])
    r=paired('H4 8 minus 4i','Rstar_accuracy',fixedacc('8')-fixedacc('4i'),groups,test=True)
    results.append(r);multiple.append(r)
    for tag,x,y in comp:
        for k in ['Z','L','Zstrict','worst','nonshock','ordinary','pre_hhi','post_hhi','pre_collision','post_collision','changed']:
            d=groupval(data,x,k)-groupval(data,y,k)
            test=k=='Z' and tag in ('H1','H3','H4','H6')
            est=paired(tag+' '+x+' minus '+y,k,d,groups,test=test,binary=test and tag in ('H4','H6'))
            if test and tag!='H1':multiple.append(est)
            results.append(est)
    holm(multiple)
    results.append(paired('NI 4i-G2 minus 4i-G1','worst',groupval(data,'4i-G2','worst')-groupval(data,'4i-G1','worst'),groups))
    return results
def summaries(data,extra=()):
    rows=list(aggregate(data,['arm',*extra],METRICS))
    arms=set(r['arm'] for r in data)
    for name,group,suffix in [('HOM',MAIN,'-G1'),('HOM2',MAIN,'-G2'),('ROT',MIX,'-G1')]:
        if all(m+suffix in arms for m in group):
            sub=[dict(r,arm=name) for r in data if r['arm'] in [m+suffix for m in group]]
            for row in aggregate(sub,['arm',*extra],METRICS):
                row['n']//=len(group);rows.append(row)
    return rows
def compact(d):
    return {k:v for k,v in d.items() if k not in ('trace','high','low','missed')}
def writestream(out,name,rows):
    with gzip.GzipFile(filename=str(out/(name+'.jsonl.gz')),mode='wb',mtime=0,compresslevel=5) as f:
        for r in rows:f.write((json.dumps(r,separators=(',',':'),allow_nan=False)+'\n').encode())
def main(raw,out):
    tables={m:read(raw,'loop',m) for m in MODELS}
    out.mkdir(exist_ok=True,parents=True)
    rs=json.loads(Path('base/lock.json').read_text())['chosen']
    cards=[];fixed=[];once=[];catalog=[]
    for m in MODELS:
        keys=[tuple(map(int,i[1:])) for i in tables[m]]
        add_scores(catalog,keys,[m],tables,-1)
        for k in keys:
            x=tables[m][keyname(k)]
            cards.append(dict(model=m,key=keyname(k),gap=k[0],fitA=k[1],fitB=k[2],duration=k[3],rotation=k[4],rank=''.join(map(str,x['order'])),correct=x['correct']))
    write(out/'finite_accuracy.csv',catalog);write(out/'cards.csv',cards)
    develop=[runone(i,m,'G1',tables) for i in range(24) for m in MAIN]
    dev=summaries(develop)
    best=min([x for x in dev if x['arm']!='HOM'],key=lambda x:(x['Z'],x['L'],x['arm']))['arm'].split('-')[0]
    write(out/'model_dev.csv',dev)
    print('R*, homogeneous family',rs,best,flush=True)
    arms=[(m,'G1') for m in (*MASK,*LL)]+[(m,'G2') for m in (*MODELS,'MIX')]+[('NONE','G3'),('4i','G0'),('4i','G2R'),(rs,'G0')]
    engineering=[runone(s,m,g,tables) for s in range(6000,6008) for m,g in arms]
    write(out/'engineering.csv',summaries(engineering))
    core=[]
    def full():
        for s in range(12000,12048):
            keys=[]
            wk=[]
            for m,g in arms:
                d=runone(s,m,g,tables,trace=True,collect=keys if (m,g)==(rs,'G1') else None,
                         sexp=once if (m,g)==('4i','G1') else None)
                wk.append((d['high'],d['low']))
                core.append(compact(d))
                yield d
            assert all(v==wk[0] for v in wk) and len(keys)==72
            add_scores(fixed,keys,MODELS,tables,s)
    writestream(out,'trajectories',full())
    writestream(out,'paired',core)
    write(out/'worlds.csv',({k:d[k] for k in ('seed','family','horizon','age','intensity','arm',*METRICS)} for d in core))
    write(out/'common_cards.csv',fixed);write(out/'one_step.csv',once)
    write(out/'main.csv',summaries(core));write(out/'by_family.csv',summaries(core,('family',)))
    write(out/'contrasts.csv',pairwise(core,rs,best,fixed))
    grid=[]
    for k in sorted(core[0]['zgrid']):
        row={'cut':k}
        for arm in ['HOM','MIX-G1','4i-G1','8-G1','4i-G2','HOM2','NONE-G3',rs+'-G1','PRE-G1']:
            row[arm]=float(groupval(core,arm,k).mean())
        grid.append(row)
    write(out/'thresholds.csv',grid)
    extra=[]
    for s in range(12000,12048):
        for c,aid in [('normal',.4),('surplus',.4),('no_shock',.4),('no_surge',.4),('perfect',.4),('main',0.),('main',.2),('alt',.4)]:
            for m,g in [(rs,'G1'),('PRE','G1'),('4i','G2'),('NONE','G3')]+[(m,'G1') for m in (*MAIN,'MIX','8')]:
                extra.append(runone(s+3000 if c=='alt' else s,m,g,tables,ctrl=c,aid=aid))
        for r in (.1,.3):
            for m,g in [('4i','G1'),('4i','G2'),(rs,'G1')]:
                extra.append(runone(s,m,g,tables,res=r))
    writestream(out,'sensitivity',extra)
    write(out/'controls.csv',summaries(extra,('control','aid','reserve')))
    print('Completed',len(core),'paired trajectories,',len(extra),'sensitivity runs.',flush=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
