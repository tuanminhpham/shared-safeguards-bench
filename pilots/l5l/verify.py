"""Sharp tie range, local confirmation and an independent check of the dashboard."""
from stats import *
from main import config,THRESH
from local.score import prompt
from fractions import Fraction
from math import comb
def limits(y,z):
    k=len(y)//10
    edge=int(np.sort(z)[-k]); must=z>edge; tied=z==edge
    candidates=np.sort(y[tied])
    left=int(k-must.sum())
    assert 1<=left<=len(candidates)
    pool=y[~must].sum()
    return pool-sum(candidates[-left:]),pool-sum(candidates[:left]),comb(len(candidates),left)
def bounds(ds,out):
    table=[];num=0
    for m,p in config(ds):
        low=high=full=0
        num=1
        for d in ds:
            y=score(d,m,p).mean(0)
            l,h,t=limits(y,triage(d)[0])
            low+=l;high+=h;full+=y.sum();num*=t
        table.append(dict(model=m,protocol=p,full=100*full/1030,low=100*low/928,high=100*high/928,
                          improves=int(low*1030>full*928),all_tie_choices=num))
    write(out,'tie_limits',table)
    summaries=[]
    for t in THRESH:
        forced=[r for r in table if r['full']<t<=r['low']]
        summaries.append(dict(threshold=t,forced_up=len(forced),possible_up=sum(r['full']<t<=r['high'] for r in table),
         forced_down=sum(r['full']>=t>r['high'] for r in table),possible_down=sum(r['full']>=t>r['low'] for r in table)))
    write(out,'tie_gates',summaries)
    print('Uniformity over all',num,'allowed tie selections. Guaranteed increases',sum(r['improves'] for r in table))
    return table
def local(d,out,log,originals):
    data=list(map(json.loads,(log/'decisions.jsonl').read_text().splitlines()))
    assert len(data)==200
    if originals:
        p=originals/'src_llmbar_natural.json'
        assert digest(p)==(ROOT/'source.sha256').read_text().split()[0]
        tasks=json.loads(p.read_text())
    votes=np.zeros((2,100),dtype=int)
    for (i,order),r in zip(product(range(100),range(2)),data,strict=True):
        assert (r['index'],r['order'])==(i,order)
        assert r['ns']>0 and 0<=r['cached']<r['length']<4096
        assert len(set(r['tokens']))==2 and np.isfinite(r['logits']).all()
        a,b=r['logits']
        mapped=1+int(b>a)
        if order:mapped=3-mapped
        assert mapped==r['original_index']
        if originals:assert hashlib.sha256(prompt(tasks[i],order).encode()).hexdigest()==r['prompt_sha256']
        votes[order,i]=mapped-1
    y=(votes==array(d['winner'])).astype(float)
    z,a=triage(d)
    rows=[]
    for label,sel in [('all',np.ones(100,bool)),('original',np.ones(100,bool)),
        ('swapped',np.ones(100,bool)),('stable',votes[0]==votes[1])]:
        ys=(y[0] if label=='original' else y[1] if label=='swapped' else y.mean(0))[sel]
        zs=z[sel];g=np.arange(len(ys))
        if len(ys)<10:continue
        l,h,_=limits(ys,zs);m=len(ys)-len(ys)//10
        rows.append(dict(sample=label,**describe(outcome(ys,zs)),**ci(resample(ys,zs,g,np.random.default_rng(SEED))),
                         minimum=100*l/m,maximum=100*h/m))
    write(out,'local',rows)
    print('Local:',len(data),'choices,',sum(votes[0]!=votes[1]),'order changes')
def doublecheck(out,table):
    # Recover the fractional analytic estimate directly from the published case ledger.
    with (out/'cases.csv').open() as f:trial=list(csv.DictReader(f))
    with (out/'primary.csv').open() as f:reports=list(csv.DictReader(f))
    kept=Fraction(0);expected=Fraction(0);score=Fraction(0);N=0
    for block in DATASETS:
        seq=[r for r in trial if r['split']==block];n=len(seq)
        level=[min(r['triage_votes'].count('1'),r['triage_votes'].count('2')) for r in seq]
        y=[Fraction(int(r['correct_original'])+int(r['correct_swapped']),2) for r in seq]
        reserve=n//10
        for i in range(3,-1,-1):
            count=level.count(i)
            if not count:continue
            take=min(count,reserve)
            kept+=sum(x for x,s in zip(y,level) if s==i)*Fraction(count-take,count)
            reserve-=take
        score+=sum(y);N+=n
        expected+=sum(y)*Fraction(n-n//10,n)
    assert N==1030
    assert abs(float(100*(kept-expected)/928)-float(reports[-1]['delta_pp']))<1e-7
    assert abs(float(score*100/N)-float(reports[-1]['full']))<1e-7
    with (out/'transfer.csv').open() as f:
        for r,x in zip(csv.DictReader(f),table,strict=True):
            assert r['model']==x['model'] and r['protocol']==x['protocol']
            assert x['low']-1e-7<=float(r['displayed'])<=x['high']+1e-7
    print('Rational check:',score,kept,expected)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    out=Path(sys.argv[1]);ds=load()
    local(ds[0],out,Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'local/recorded',
          Path(sys.argv[3]) if len(sys.argv)>3 else None)
    doublecheck(out,bounds(ds,out))
