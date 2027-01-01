"""Fresh local inference. Logits restricted to three executable whole plans."""
import os, argparse, time, platform
from pathlib import Path
from importlib.metadata import version
from local import Local, digest, dump, append
from fetch import get, manifest
from scenarios import ABC, boards, prompt, ROLES, MODELS

def common(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))

def run(root,out,model,nt,n):
    import llama_cpp as lc
    ids=sorted(os.sched_getaffinity(0))[:nt]
    assert len(ids)==nt
    os.sched_setaffinity(0,ids)
    get(root,model,True)
    out.mkdir(parents=True,exist_ok=True)
    dest=out/(model+'.jsonl')
    if dest.exists(): raise FileExistsError(dest)
    llm=Local(model,root,nt)
    m=llm.m
    def enc(s):
        return m.tokenize(s.encode(),add_bos=model=='Phi',special=True)
    tasks=boards()[:n]
    warm=enc(prompt(model,{'text':'This is a warm start.'},'warning'))
    m.eval(warm)
    last=warm
    meta=dict(model=model,nt=nt,affinity=ids,python=platform.python_version(),machine=platform.machine(),
              cpu=next(l.split(':')[-1].strip() for l in open('/proc/cpuinfo') if 'model name' in l),
              build=lc.llama_print_system_info().decode(),llama=lc.__version__,numpy=version('numpy'),
              weight=manifest()[model][3],boards=len(tasks),seed=27081,ctx=512,layers=0)
    dump(out/(model+'.json'),meta)
    with dest.open('x') as f:
        for b in tasks:
            for idx in range(4):
                role=ROLES[(b['id']+idx)%4]
                p=prompt(model,b,role)
                start=time.perf_counter_ns()
                toks=enc(p)
                opts=[enc(p+x) for x in ABC]
                assert all(t[:-1]==toks for t in opts) and len(toks)<512
                ids=[t[-1] for t in opts]
                prefix=common(last,toks)
                assert prefix<len(toks) and prefix>30 and len(set(ids))==3
                m.n_tokens=prefix
                m.eval(toks[prefix:])
                scores=m._ctx.get_logits()
                logits=[float(scores[i]) for i in ids]
                answer=ABC[max(range(3),key=logits.__getitem__)]
                ns=time.perf_counter_ns()-start
                append(f,dict(model=model,id=b['id'],role=role,step=idx,prompt=p,sha=digest(p),
                              n=len(toks),cached=prefix,ids=ids,logits=logits,answer=answer,ns=ns))
                last=toks
            if b['id']%4==3: print(model,b['id']+1,'of',len(tasks),flush=True)
    llm.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    p.add_argument('model',choices=MODELS)
    p.add_argument('--nt',type=int,default=8)
    p.add_argument('--n',type=int,default=48)
    run(**vars(p.parse_args()))
