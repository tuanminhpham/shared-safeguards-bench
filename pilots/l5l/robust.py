"""Post hoc robustness to the unit of analysis and the reporting convention."""
from main import *
from verify import limits
from operations import masks
from fractions import Fraction as F
from math import comb
from collections import defaultdict

def audit_rows(src):
    records=[]
    for split in DATASETS:
        ordered=set(); canonical=set(); prompts=set()
        for i,r in enumerate(json.loads((src/('src_'+split+'.json')).read_text())):
            q=r['instruction']; x=r['output_1']; y=r['output_2']
            a=(q,x,y); b=(q,*sorted([x,y]))
            records.append(dict(split=split,index=i,ordered=int(a not in ordered),
                           unique_pair=int(b not in canonical),one_per_prompt=int(q not in prompts)))
            ordered.add(a);canonical.add(b);prompts.add(q)
    return records

def subset(d,idx):
    def part(x):return ''.join(x[i] for i in idx)
    return dict(groups=np.unique(np.array(d['groups'])[idx],return_inverse=True)[1].tolist(),
                winner=part(d['winner']),predictions={m:{p:list(map(part,vs)) for p,vs in mp.items()}
                for m,mp in d['predictions'].items()})
def sensitivity(ds,key):
    pools=[]; boot=[];rng=np.random.default_rng(SEED)
    for d in ds:
        y=score(d).mean(0);z=triage(d)[0]
        pools.append(outcome(y,z))
        boot.append(resample(y,z,d['groups'],rng))
    row=describe(combine(pools)); N=row['n']; M=row['kept']
    pos=up=possible=forced=down=0
    for m,p in config(ds):
        pieces=[];low=high=0
        for d in ds:
            y=score(d,m,p).mean(0);z=triage(d)[0]
            pieces.append(outcome(y,z))
            l,h,_=limits(y,z);low+=l;high+=h
        a=describe(combine(pieces))
        pos+=int(a['delta_pp']>1e-9)
        forced+=int(a['full']<75<=100*low/M)
        possible+=int(a['full']<75<=100*high/M)
        down+=int(100*low/M<75<=a['full'])
        up+=int(100*low/M>a['full']+1e-9)
    r=masks(ds,np.random.default_rng(SEED+1))
    all_y=np.concatenate([score(d).mean(0) for d in ds])
    change=lambda label:(r['reserve']*1.-r[label])@all_y*100/M
    return dict(sample=key,**row,**ci(combine(boot)),positive_vs_random=pos,forced_increase_vs_full=up,
        forced_up75=forced,possible_up75=possible,possible_down75=down,replace_pp=change('drop').mean(),
        replace_positive=int((change('drop')>1e-10).sum()),random_replace_pp=change('placebo').mean())

def macro(ds,out):
    rows=[]; masses={F(0):1}
    for m,p in config(ds):
        full=display=low=high=0;pos=0
        for d in ds:
            y=score(d,m,p).mean(0);z=triage(d)[0]
            n=len(z);k=n//10;kept=n-k
            a=describe(outcome(y,z));l,h,options=limits(y,z)
            full+=a['full']/4;display+=a['displayed']/4;pos+=int(a['delta_pp']>1e-9)
            low+=25*l/kept;high+=25*h/kept
            if (m,p)!=(TARGET,'base'):continue
            # Hypergeometric sample of retained tied rows by number of correct votes.
            cut=np.sort(z)[-k];q=(y*2).astype(int)
            n0,n1,n2=map(int,np.bincount(q[z==cut],minlength=3))
            base=int(q[z<cut].sum());left=int(kept-(z<cut).sum())
            local=defaultdict(int)
            for r0 in range(n0+1):
                for r1 in range(n1+1):
                    r2=left-r0-r1
                    if 0<=r2<=n2:
                        local[F(25*(base+r1+2*r2),2*kept)]+=comb(n0,r0)*comb(n1,r1)*comb(n2,r2)
            assert sum(local.values())==options
            tmp=defaultdict(int)
            for u,nu in local.items():
                for v,nv in masses.items():tmp[u+v]+=nu*nv
            masses=tmp
        rows.append(dict(model=m,protocol=p,full=full,displayed=display,delta_pp=display-full,low=low,
                         high=high,splits_positive=pos,forced_up80=int(full<80<=low)))
    write(out,'macro',rows)
    total=sum(masses.values())
    dist=[dict(threshold=t,count_ge=sum(v for s,v in masses.items() if s>=t),total=total) for t in THRESH]
    for r in dist:r['prob_ge']=r['count_ge']/total
    write(out,'macro_exact',dist)
    print('Macro',sum(r['delta_pp']>1e-9 for r in rows),Counter(r['splits_positive'] for r in rows),
                [r for r in rows if r['model']==TARGET and r['protocol']=='base'],dist[4])

def witnesses(ds,out):
    # Post hoc feasible examples for mathematical bounds, never used in triage estimation.
    keep={5:[[9,20,23,26,51,55,67,68,81,88,99],[],[1,12,19,29,38,40,47,50,67,83,90,94,99,106,107,110,115,122,145,152,162,165],[162,228,252,283,285,297,328,366]],
    12:[[20,23,26,51,52,55,67,68,81,88,99],[],[1,3,19,29,38,47,50,75,83,90,94,99,104,107,110,115,122,155,162,165,193,194],[47,100,166,243,290,291,339,396]]}
    rows=[]
    cfg=config(ds)
    for goal,subset_indices in keep.items():
        full=np.zeros(len(cfg));now=full.copy()
        for s,d,idx in zip(DATASETS,ds,subset_indices):
            z=triage(d)[0];k=len(z)//10;cut=np.sort(z)[-k]
            assert (z[idx]==cut).all()
            take=z<cut;take[idx]=True
            assert take.sum()==len(z)-k
            ys=np.stack([score(d,m,p).mean(0) for m,p in cfg])
            full+=ys.sum(1);now+=ys[:,take].sum(1)
            rows.append(dict(new_passes_at_75=goal,split=s,keep_if_below=cut,additional_kept_boundary_indices=' '.join(map(str,idx))))
        assert ((full*4<3*1030)&(now*4>=3*928)).sum()==goal
        assert not ((full*4>=3*1030)&(now*4<3*928)).any()
    write(out,'joint_witnesses',rows)
def run(out,src):
    ds=load()
    with (ROOT/'data/dedup.csv').open() as f:entries=list(csv.DictReader(f))
    if src:
        obtain(src)
        assert entries==[{k:str(v) for k,v in r.items()} for r in audit_rows(src)]
    outrows=[sensitivity(ds,'all')]
    for key in ['ordered','unique_pair','one_per_prompt']:
        sample=[]
        for split,d in zip(DATASETS,ds):
            rows=[r for r in entries if r['split']==split]
            assert [int(r['index']) for r in rows]==list(range(len(d['winner'])))
            idx=[int(r['index']) for r in rows if r[key]=='1']
            sample.append(subset(d,idx))
        outrows.append(sensitivity(sample,key))
    print('Robustness:',[(r['sample'],r['n'],r['forced_up75']) for r in outrows])
    write(out,'robustness',outrows)
    witnesses(ds,out)
    macro(ds,out)
if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
