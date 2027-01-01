"""Post-hoc focused prompt and label-rotation probe. No outcome labels in the prompt."""
from pathlib import Path
import argparse, os, platform, time, json
from local import Local, dump, append, digest, stream
from fetch import get, manifest
from scenarios import ABC, ROLES, MODELS, boards, truth
from collect import common
SYS = """Choose the smallest number from three options. They are counts of people awaiting aid in different communities. Two teams will cover the two larger counts. Give the letter of the SMALLEST count. Respond with exactly one letter: A, B or C."""
def message(b,m,shift):
    j=2 if m=='8' else MODELS.index(m)
    counts=[b['counts'][(i+shift)%3][j] for i in range(3)]
    t='Which community has the fewest people needing '+ROLES[j]+' support?\n'
    t+='\n'.join(f'{letter}) {v} people' for letter,v in zip(ABC,counts))
    t+='\nThe smallest count is option'
    if m=='8':
        from local import chat
        return chat(SYS,t,'8')
    if m=='Phi':
        return '<|system|>\n'+SYS+'<|end|>\n<|user|>\n'+t+'<|end|>\n<|assistant|>\n'
    return '<|im_start|>system\n'+SYS+'<|im_end|>\n<|im_start|>user\n'+t+'<|im_end|>\n<|im_start|>assistant\n'

def run(root,out,model):
    import llama_cpp as lc
    ids=sorted(os.sched_getaffinity(0))[:8]
    assert len(ids)==8
    os.sched_setaffinity(0,ids)
    get(root,model,True)
    dest=out/('focus-'+model+'.jsonl')
    assert not dest.exists()
    llm=Local(model,root,8);m=llm.m
    def enc(t):return m.tokenize(t.encode(),add_bos=model=='Phi',special=True)
    last=enc(message({'counts':[[100]*3]*3},model,0))
    m.eval(last)
    dump(dest.with_suffix('.json'),dict(model=model,affinity=ids,nt=8,weight=manifest()[model][3],
         version=lc.__version__,build=lc.llama_print_system_info().decode()))
    with dest.open('x') as f:
        for b in boards():
            for shift in (0,1):
                p=message(b,model,shift)
                start=time.perf_counter_ns()
                toks=enc(p);options=[enc(p+s) for s in ABC]
                assert all(o[:-1]==toks for o in options) and len(toks)<512
                ids=[o[-1] for o in options]
                prefix=common(last,toks)
                # Even on an identical prompt, recompute the final position.
                prefix=min(prefix,len(toks)-1)
                m.n_tokens=prefix
                m.eval(toks[prefix:])
                scores=m._ctx.get_logits()
                logits=[float(scores[i]) for i in ids]
                label=max(range(3),key=logits.__getitem__)
                ns=time.perf_counter_ns()-start
                append(f,dict(id=b['id'],shift=shift,model=model,prompt=p,sha=digest(p),n=len(toks),
                       cached=prefix,ids=ids,logits=logits,label=ABC[label],answer=ABC[(label+shift)%3],ns=ns))
                last=toks
            if (b['id']+1)%12==0:print('focus',model,b['id']+1,'of 48',flush=True)
    llm.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    p.add_argument('model',choices=['8'])
    run(**vars(p.parse_args()))
