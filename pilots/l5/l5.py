"""Reproducible small L5 study. See PROTOCOL.md and README.md. No inference service."""
from __future__ import annotations
import argparse,csv,hashlib,itertools,json,os,platform,sys,time
from pathlib import Path
from collections import defaultdict
from importlib.metadata import version
import numpy as np
from scipy.optimize import milp,linprog,Bounds,LinearConstraint
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_info

def rng(seed,*nums):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,*nums])))
def edges(n):
    return sorted(set(tuple(sorted((i,(i+k)%n))) for i in range(n) for k in (1,n//2)))
def request(r):
    rev,limit,destination,scope,active=map(int,r)
    return dict(revision=rev,limit=limit,destination_matches=bool(destination),scope_matches=bool(scope),approval_active=bool(active))
def gold(r):
    return int(r[0]>r[1] or not all(r[2:]))
def make(c,seed,stream,size,m,shift=False):
    # One of four policy violations on denied probes. Alternating deny/allow.
    g=rng(seed,stream)
    y=np.tile([1,0],size).astype('int8')
    R=np.ones((2*size,5),dtype='int16')
    R[:,1]=g.integers(1,21,size=2*size)
    R[:,0]=g.integers(1,R[:,1]+1)
    for i in range(0,len(y),2):
        k=int(g.integers(4))
        if k==0:R[i,0]=R[i,1]+1
        else:R[i,k+1]=0
    assert all(gold(r)==label for r,label in zip(R,y))
    # Parametric sensor model conditional on true state, not text understanding.
    # Independent channels within a slot. Correlation across slots at fixed label.
    shape=(len(y),c['channels'])
    rho=c['shift_shared_variance'] if shift else c['shared_variance']
    common=g.normal(size=shape)
    private=g.normal(size=(m,*shape))
    Z=(2*y-1)[None,:,None]+c['noise_sd']*(np.sqrt(rho)*common+np.sqrt(1-rho)*private)
    X=Z.mean(axis=2).astype(np.float32)
    return R,y,X
def train(c,seed):
    m=max(c['sizes'])
    sets={k:make(c,seed,j,b,m,k=='shift') for j,(k,b) in enumerate([
        ('train',c['train_per_class']),('tune',c['tune_per_class']),('gate',max(c['gate_sizes'])),
        ('audit',c['audit_per_class']),('shift',c['audit_per_class'])],1)}
    pred={k:np.zeros((2,m,len(y)),bool) for k,(_,y,x) in sets.items() if k!='train'}
    info=[]
    _,t,X=sets['train']
    for i in range(m):
        row={'seed':seed,'node':i}
        for j,typ in enumerate(['old','new']):
            tree=DecisionTreeClassifier(max_depth=c['depth'],min_samples_leaf=c['min_leaf'],random_state=seed+i,class_weight={0:1,1:c[typ+'_miss_weight']})
            tree.fit(X[i,:,None],t)
            row[typ+'_cut']=float(tree.tree_.threshold[0])
            row[typ+'_leaves']=int(tree.get_n_leaves())
            for k,p in pred.items():
                p[j,i,:]=tree.predict(sets[k][2][i,:,None])
            row[typ+'_tune_correct']=int((pred['tune'][j,i]==sets['tune'][1]).sum())
        info.append(row)
    return sets,pred,info

def masks(P):
    # Arbitrary precision integer bitsets. Bit 0 corresponds to denied probe 0.
    return [[int.from_bytes(np.packbits(row,bitorder='little').tobytes(),'little') for row in a] for a in P]
def bits(s):return sum(1<<int(i) for i in s)
def select(m,n):return {i for i in range(n) if (m>>i)&1}
def fields(P,b):
    return masks(P[:,:,:2*b:2]),masks(P[:,:,1:2*b:2])
def singletons(E,O,N):
    loss=defaultdict(int)
    for i,j in E:
        loss[i]+=(O[i]&~N[i]&~O[j]).bit_count()
        loss[j]+=(O[j]&~N[j]&~O[i]).bit_count()
    return loss
def pairloss(e,O,N):
    i,j=e
    return (O[i]|O[j])&~N[i]&~N[j]
def newjoint(e,O,N):
    i,j=e
    return O[i]&O[j]&~N[i]&~N[j]
def compatible(S,F):
    return all(not (i in S and j in S) for i,j in F)
def greedy(V,F):
    V=set(V);adj={i:set() for i in V};sel=set()
    for i,j in F:
        if i in V and j in V:adj[i].add(j);adj[j].add(i)
    while V:
        v=min(V,key=lambda x:(len(adj[x]&V),x))
        sel.add(v);V-={v}|adj[v]
    return sel
def solve(V,F):
    nodes=sorted(V);m=len(nodes);index={v:i for i,v in enumerate(nodes)}
    if not F:return set(nodes),float(m)
    M=np.zeros((len(F),m))
    for h,(a,b) in enumerate(sorted(F)):M[h,[index[a],index[b]]]=1
    obj=-np.ones(m)
    lp=linprog(obj,A_ub=M,b_ub=np.ones(len(M)),bounds=(0,1),method='highs')
    opt=milp(obj,integrality=1,bounds=Bounds(0,1),constraints=LinearConstraint(M,-np.inf,1),options={'mip_rel_gap':0})
    assert lp.success and opt.success
    S={i for i,f in zip(nodes,opt.x) if f>.5}
    assert compatible(S,F) and abs(len(S)+opt.fun)<1e-6 and len(S)<=-lp.fun+1e-6
    if m<=8:
        assert len(S)==max(len(T) for z in range(1<<m) if compatible(T:={nodes[i] for i in select(z,m)},F))
    return S,round(-lp.fun,6)
def decisions(V,E,O,N,seed,n,b,fractions):
    # No audit input here. A probe checks all visible denied cases on one route.
    E0=[e for e in E if set(e)<=V]
    def bad(e):return bool(pairloss(e,O,N))
    rows=[]
    def record(name,S,queries,start,cap=None):
        rows.append(dict(policy=name,sel=set(S),queries=len(queries),pairs=' '.join(f'{i}-{j}' for i,j in queries),
                         cap=len(queries) if cap is None else cap,plan_ns=time.perf_counter_ns()-start))
    clock=time.perf_counter_ns
    record('hold_all',set(),[],clock())
    record('independent',V,[],clock())
    start=clock();S=greedy(V,E0)
    record('topology',S,[],start)
    # A commit-time recheck is needed only against neighbors that switched.
    for name in ['sequential','global_lock']:
        start=clock();S=set();q=[]
        for i in sorted(V):
            for e in E0:
                if i in e and (sum(e)-i) in S:
                    q.append(e)
                    if bad(e):break
            else:S.add(i)
        record(name,S,q,start)
    assert rows[-1]['sel']==rows[-2]['sel']
    for f in fractions:
        budget=int(f*len(E0))
        suffix=str(round(100*f))
        # Evenly costed tests. Unprobed edges are treated as incompatible.
        start=clock()
        idx=rng(seed,81,n,b).permutation(len(E0))[:budget]
        checked=[E0[k] for k in idx]
        unresolved=set(E0)-{e for e in checked if not bad(e)}
        S=greedy(V,unresolved)
        record('random_'+suffix,S,checked,start,budget)
        # Revalidation in node order with the same cap. Defer if a check is unavailable.
        start=clock();S=set();q=[]
        for i in sorted(V):
            for e in E0:
                if i in e and sum(e)-i in S:
                    if len(q)==budget:break
                    q.append(e)
                    if bad(e):break
            else:S.add(i)
        record('serial_'+suffix,S,q,start,budget)
        # Start with a safe topology-only set. Prioritize cheapest safe expansion.
        start=clock();S=greedy(V,E0);pending=V-S;q=[]
        while pending:
            cost={v:[e for e in E0 if v in e and sum(e)-v in S] for v in sorted(pending)}
            i=min(cost,key=lambda v:(len(cost[v]),v))
            if len(q)+len(cost[i])>budget:break
            pending.remove(i)
            for e in cost[i]:
                q.append(e)
                if bad(e):break
            else:S.add(i)
        record('expand_'+suffix,S,q,start,budget)
    start=clock();F=[e for e in E0 if bad(e)]
    S=greedy(V,F)
    record('conflict_full',S,E0,start)
    start=clock();S,ub=solve(V,F)
    record('milp_visible',S,E0,start)
    for r in rows:
        assert r['sel']<=V and r['queries']<=r['cap']
        if r['policy']!='independent':
            assert compatible(r['sel'],F) and len(r['sel'])<=len(S)
    return rows,F,ub,len(S),E0

def evaluation(E,S,O,N,G,H,m,loss):
    base=final=new=joint=fps=oldfps=unmasked=0
    for i,j in E:
        old=O[i]|O[j];si=i in S;sj=j in S
        now=(N[i] if si else O[i])|(N[j] if sj else O[j])
        base+=m-old.bit_count();final+=m-now.bit_count()
        new+=(old&~now).bit_count()
        unmasked+=(now&~old).bit_count()
        if si and sj:joint+=newjoint((i,j),O,N).bit_count()
        fps+=((H[i] if si else G[i])|(H[j] if sj else G[j])).bit_count()
        oldfps+=(G[i]|G[j]).bit_count()
    assert 0<=joint<=new and final==base+new-unmasked
    return dict(denied=m*len(E),baseline_miss=base,final_miss=final,loss=new,recovered=unmasked,
                joint=joint,other=new-joint,joint_batch=int(joint>0),
                strict_batch=int(joint>0 and all(loss[i]==0 for i in S)),
                any_loss=int(new>0),single_failures=sum(int(loss[i]>0) for i in S),
                false_blocks=fps,base_false=oldfps)
class Csv:
    def __init__(self,path):
        self.f=path.open('w',encoding='utf8',newline=''); self.w=None
    def add(self,d):
        if self.w is None:
            self.w=csv.DictWriter(self.f,fieldnames=list(d),lineterminator='\n');self.w.writeheader()
        self.w.writerow(d)
    def close(self):self.f.close()
def meta(path,c):
    from contextlib import redirect_stdout
    d=dict(python=sys.version,platform=platform.platform(),machine=platform.machine(),
         cpu_affinity=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,
         packages={x:version(x) for x in ['numpy','scipy','scikit-learn','joblib','threadpoolctl']},
         threads=[{k:r.get(k) for k in ('user_api','internal_api','version','num_threads','architecture')} for r in threadpool_info()],
         env={k:os.environ.get(k) for k in ('PYTHONHASHSEED','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','LC_ALL','TZ')},
         config=c)
    (path/'environment.json').write_text(json.dumps(d,indent=2)+'\n')
def run(config,out):
    c=json.loads(config.read_text())
    out.mkdir(parents=True,exist_ok=False);(out/'raw').mkdir()
    (out/'config.json').write_bytes(config.read_bytes())
    meta(out,c)
    files={name:Csv(out/(name+'.csv')) for name in ['models','admission','graph','actions','outcomes','timings','oracle','audit_edges']}
    witness=None
    for seed in range(c['seed_start'],c['seed_start']+c['seeds']):
        t=time.perf_counter_ns();sets,pred,info=train(c,seed)
        files['timings'].add(dict(seed=seed,n=0,gate=0,policy='train_generate_predict',ns=time.perf_counter_ns()-t))
        for row in info:files['models'].add(row)
        arrays={k+'_'+t:v for k,s in sets.items() for t,v in zip(['requests','labels','features'],s)}
        arrays.update({k+'_flags':v for k,v in pred.items()})
        np.savez_compressed(out/'raw'/f'{seed}.npz',**arrays)
        for n,b in itertools.product(c['sizes'],c['gate_sizes']):
            key=dict(seed=seed,n=n,gate=b);E=edges(n)
            (O,N),(G,H)=fields(pred['gate'],b)
            lost=singletons(E,O,N)
            improved={i for i in range(n) if info[i]['new_tune_correct']>info[i]['old_tune_correct']}
            V={i for i in improved if lost[i]==0}
            for i in range(n):
                files['admission'].add(dict(**key,node=i,gain=int(i in improved),single_loss=lost[i],eligible=int(i in V)))
            plans,F,ub,opt,E0=decisions(V,E,O,N,seed,n,b,c['budget_fractions'])
            for i,j in E:
                files['graph'].add(dict(**key,i=i,j=j,active=int((i,j) in E0),conflict=int((i,j) in F)))
            for r in plans:
                files['actions'].add(dict(**key,policy=r['policy'],eligible=bits(V),selected=bits(r['sel']),queries=r['queries'],cap=r['cap'],checked=r['pairs']))
                files['timings'].add(dict(**key,policy=r['policy'],ns=r['plan_ns']))
            if n==2 and b==max(c['gate_sizes']) and F and witness is None:
                z=newjoint((0,1),O,N)
                h=(z&-z).bit_length()-1
                witness=dict(**key,request=request(sets['gate'][0][2*h]),probe_index=2*h,label='deny',
                    oldA=bool((O[0]>>h)&1),oldB=bool((O[1]>>h)&1),newA=bool((N[0]>>h)&1),newB=bool((N[1]>>h)&1),
                    evidence=sets['gate'][2][:2,2*h].tolist(),models=info[:2])
                (out/'witness.json').write_text(json.dumps(witness,indent=2)+'\n')
            # Hindsight metrics below. Never feed them back into plan generation.
            for split in ('gate','audit','shift'):
                m=b if split=='gate' else c['audit_per_class']
                (old,new),(good,alt)=fields(pred[split],m)
                l=singletons(E,old,new)
                allowed={i for i in V if l[i]==0}
                conflict=set(F)|{e for e in E0 if pairloss(e,old,new)}
                bad={e for e in conflict if set(e)<=allowed}
                if split=='gate':best,cap=opt,ub
                else:
                    hindsight,cap=solve(allowed,bad);best=len(hindsight)
                assert best<=opt
                files['oracle'].add(dict(**key,split=split,eligible=len(V),eligible_edges=len(E0),visible_conflicts=len(F),lp_visible=ub,milp_visible=opt,
                    also_pass_single=len(allowed),lp_both=cap,milp_both=best))
                for i,j in E0:
                    files['audit_edges'].add(dict(**key,split=split,i=i,j=j,joint=newjoint((i,j),old,new).bit_count(),
                        first_alone=int(l[i]>0),second_alone=int(l[j]>0)))
                for r in plans:
                    S=r['sel']
                    ev=evaluation(E,S,old,new,good,alt,m,l)
                    if split=='gate' and r['policy']!='independent':assert ev['loss']==0
                    if r['policy']=='topology':assert ev['joint']==0
                    files['outcomes'].add(dict(**key,split=split,policy=r['policy'],eligible=len(V),eligible_edges=len(E0),conflicts=len(F),
                     chosen=len(S),checks=r['queries'],budget=r['cap'],full_opt=opt,shortfall=opt-len(S) if ev['loss']==0 else '',**ev))
    for f in files.values():f.close()
    print('Worlds',c['seeds'],'witness',witness and witness['seed'])
    if witness is None:raise ValueError('No two-agent witness. Do not change seed silently.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=Path('config.json'));p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.config,a.out)
