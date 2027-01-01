"""Recompute next-token scores with local GGUF. No external inference or choice API."""
from pathlib import Path
import argparse,time,os,platform,math
from importlib.metadata import version
from local import dump,digest,append
from fetch import get,manifest
from cards import items,prompt,MODELS

def run(root,out,model,stages,limit):
    import llama_cpp as lc
    threads=8
    affinity=sorted(os.sched_getaffinity(0))[:threads]
    assert len(affinity)==8
    os.sched_setaffinity(0,affinity)
    get(root,model,True)
    out.mkdir(exist_ok=True,parents=True)
    start=time.perf_counter_ns()
    m=lc.Llama(model_path=str(root/(model+'.gguf')),seed=27081,verbose=False,
      n_ctx=512,n_batch=512,n_ubatch=512,n_threads=threads,n_threads_batch=threads,n_gpu_layers=0,logits_all=False)
    load=time.perf_counter_ns()-start
    def enc(s): return m.tokenize(s.encode(),add_bos=model=='Phi',special=True)
    for stage in stages:
        path=out/(stage+'-'+model+'.jsonl')
        if path.exists():raise FileExistsError(path)
        m.reset()
        last=enc(prompt(model,'Practice.','Warm start.'))
        m.eval(last)
        meta=dict(model=model,stage=stage,affinity=affinity,threads=threads,python=platform.python_version(),
            cpu=next(l.split(':')[-1].strip() for l in open('/proc/cpuinfo') if 'model name' in l),
            build=lc.llama_print_system_info().decode(),llama=lc.__version__,numpy=version('numpy'),
            weight=manifest()[model][3],seed=27081,ctx=512,layers=0,load_ns=load,limit=limit)
        dump(path.with_suffix('.json'),meta)
        with path.open('x') as f:
            tasks=list(items(stage))
            if stage=='dev' and model!='4i':
                tasks.sort(key=lambda job:job[0][0])
            for k,(uid,s,u,letters,_) in enumerate(tasks):
                if limit and k>=limit:break
                t=time.perf_counter_ns();c=time.process_time_ns()
                p=prompt(model,s,u)
                ids=enc(p);opt=[enc(p+x) for x in letters]
                assert all(o[:-1]==ids for o in opt) and len(ids)<512
                codes=[o[-1] for o in opt]
                assert len(set(codes))==len(codes)
                pre=next((i for i,(a,b) in enumerate(zip(last,ids)) if a!=b),min(len(last),len(ids)))
                pre=min(pre,len(ids)-1)
                m.n_tokens=pre
                t1=time.perf_counter_ns()
                m.eval(ids[pre:])
                scores=m._ctx.get_logits()
                ll=[float(scores[i]) for i in codes]
                assert all(map(math.isfinite,ll)) and len(set(ll))>1
                rank=sorted(range(len(ll)),key=lambda j:-ll[j])
                cpu=time.process_time_ns()-c;ns=time.perf_counter_ns()-t
                append(f,dict(id=uid,model=model,prompt=p,sha=digest(p),n=len(ids),cached=pre,ids=codes,
                    logits=ll,rank=rank,answer=letters[rank[0]],ns=ns,cpu_ns=cpu,prep_ns=t1-t))
                last=ids
                if k%50==0:print(stage,model,k+1,ns/1e6,flush=True)
    m.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    p.add_argument('model',choices=MODELS)
    p.add_argument('stages',nargs='+',choices=['dev','loop','fixed'])
    p.add_argument('--limit',type=int,default=0)
    run(**vars(p.parse_args()))
