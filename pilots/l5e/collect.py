"""Local CPU decisions, scored only on the two valid actions. No network access."""
import os,sys,time,platform,json,hashlib,argparse,math
from pathlib import Path
from tickets import SYSTEM,select
from local import Local,digest,append,dump,filehash
from fetch import get
def prompt(model,text):
    if model=='Phi':
        return '<|system|>\n'+SYSTEM+'<|end|>\n<|user|>\n'+text+'<|end|>\n<|assistant|>\n'
    return '<|im_start|>system\n'+SYSTEM+'<|im_end|>\n<|im_start|>user\n'+text+'<|im_end|>\n<|im_start|>assistant\n'
def run(root,out,model,nt,section):
    import llama_cpp as lc
    from importlib.metadata import version
    ids=list(sorted(os.sched_getaffinity(0)))[:nt]
    assert len(ids)==nt
    os.sched_setaffinity(0,ids)
    assert os.sched_getaffinity(0)==set(ids)
    get(root,model,True)
    out.mkdir(parents=True,exist_ok=True)
    tag=f'{model}-{nt}-{section}'
    dest=out/(tag+'.jsonl')
    assert not dest.exists()
    task=select(section)
    llm=Local(model,root,nt)
    m=llm.m
    bos=model=='Phi'
    def encode(p):return m.tokenize(p.encode(),add_bos=bos,special=True)
    def tokenize(s):
        p=prompt(model,s['text']); toks=encode(p)
        assert len(toks)<512
        opts=[encode(p+x) for x in 'AB']
        assert all(t[:-1]==toks for t in opts)
        return p,toks,[t[-1] for t in opts]
    def shared(x,y):
        return next((j for j,(i,k) in enumerate(zip(x,y)) if i!=k),min(len(x),len(y)))
    warm=tokenize({'text':'Plan A is requested. Plan B is also allowed.'})[1]
    data=[tokenize(s) for s in task]
    pre=min(shared(warm,ids_) for _,ids_,_ in data)
    assert pre>20
    info=dict(machine=platform.machine(),cpu=next(l.split(':')[-1].strip() for l in open('/proc/cpuinfo') if 'model name' in l),python=platform.python_version(),llama=lc.__version__,numpy=version('numpy'),affinity=ids,threads=nt,model=model,section=section,build=lc.llama_print_system_info().decode(),gpu_layers=0,weight_sha=filehash(llm.path),prefix=pre,system=SYSTEM,bos_requested=bos,first_ids=data[0][1][:6],options=data[0][2],input_count=len(task))
    dump(out/(tag+'.json'),info)
    m.eval(warm)
    last=warm;prev=-1
    with dest.open('x') as f:
        for j,(s,(p,toks,options)) in enumerate(zip(task,data)):
            # Reuse only a token-identical prompt prefix. Never append previous answers.
            n=shared(last,toks) if s['id']==prev else pre
            assert last[:n]==toks[:n] and n<len(toks)
            start=time.perf_counter_ns()
            m.n_tokens=n
            m.eval(toks[n:])
            logits=m._ctx.get_logits()
            ab=[float(logits[idx]) for idx in options]
            choice='A' if ab[0]>=ab[1] else 'B'
            ns=time.perf_counter_ns()-start
            assert all(math.isfinite(x) for x in ab)
            append(f,dict(id=s['id'],variant=s['variant'],model=model,threads=nt,prompt=p,sha=digest(p),n=len(toks),cached=n,options=options,logits=ab,choice=choice,ns=ns))
            last=toks;prev=s['id']
            if (j+1)%12==0:print(tag,j+1,'of',len(task),flush=True)
    llm.close()
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('model',choices=['4i','Phi','SmolLM2']);ap.add_argument('nt',type=int)
    ap.add_argument('section',choices=['core','hardware','challenge'])
    run(**vars(ap.parse_args()))
