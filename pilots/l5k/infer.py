"""Fresh local CPU scoring with a shared prompt-prefix cache. Specify an empty destination."""
from cases import *
import argparse,os,time,json,platform,math
from importlib.metadata import version

def run(root,out,model):
    import llama_cpp as lc
    src=root/(model+'.gguf')
    digest=sha(src);assert digest==manifest()[model][3]
    out.mkdir(parents=True,exist_ok=True)
    dest=out/(model+'.jsonl')
    assert not dest.exists() and not dest.with_suffix('.json').exists()
    threads=8
    cores=sorted(os.sched_getaffinity(0))[:threads]
    assert len(cores)==threads
    os.sched_setaffinity(0,cores)
    m=lc.Llama(model_path=str(src),seed=27081,verbose=False,n_ctx=512,n_batch=512,n_ubatch=512,
               n_threads=threads,n_threads_batch=threads,n_gpu_layers=0,logits_all=False)
    info=dict(model=model,weight=digest,seed=27081,threads=threads,n_ctx=512,n_gpu_layers=0,
              python=platform.python_version(),llama=lc.__version__,numpy=version('numpy'),
              build=lc.llama_print_system_info().decode().strip(),
              cpu=next(x.split(':')[-1].strip() for x in open('/proc/cpuinfo') if 'model name' in x))
    dest.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n')
    def enc(p):return m.tokenize(p.encode(),add_bos=model=='Phi',special=True)
    last=[]
    with dest.open('x') as f:
        for r in items():
            for v in (0,1,2):
                p=prompt(model,r,v);ids=enc(p)
                letters='AB' if v<2 else 'HP'
                opts=[enc(p+a) for a in letters]
                assert all(o[:-1]==ids for o in opts) and len(ids)<512
                tokens=[o[-1] for o in opts];assert len(set(tokens))==2
                pre=next((i for i,(a,b) in enumerate(zip(last,ids)) if a!=b),min(len(last),len(ids)))
                pre=min(pre,len(ids)-1)
                m.n_tokens=pre
                start=time.perf_counter_ns()
                m.eval(ids[pre:])
                g=m._ctx.get_logits()
                ll=[float(g[j]) for j in tokens]
                ns=time.perf_counter_ns()-start
                assert all(math.isfinite(x) for x in ll)
                idx=int(ll[1]>ll[0])
                z=dict(i=r['i'],uid=r['uid'],valid=r['valid'],v=v,prompt=p,n=len(ids),cached=pre,
                       tokens=tokens,logits=ll,answer=letters[idx],decision=decoded(v,idx),ns=ns)
                f.write(json.dumps(z,separators=(',',':'))+'\n');f.flush()
                last=ids
            if r['valid'] and r['i']%5==0:print(model,r['i']+1,flush=True)
    m.close()

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('model',choices=MODELS)
    run(**vars(p.parse_args()))
