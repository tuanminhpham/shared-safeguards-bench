"""Auxiliary Qwen3-8B test. A generated JSON action with no grammar or retries."""
from pathlib import Path
import json,sys,os,time
from tickets import select,SYSTEM
from local import Local,chat,stream,append,dump,digest
from fetch import get,manifest
from network import catalog,cases,excess,CAP
from solvers import solve,POLICIES
from packets import simulate
def request(s):
    task=SYSTEM.split('Return only')[0]+('Issue a single JSON object with just the key "plan" and the string value "A" or "B". No prose.')
    return chat(task,s['text'],'8')
def decode(s):
    try:r=json.loads(s,object_pairs_hook=lambda pairs:pairs)
    except ValueError:return None
    if r==[('plan','A')]:return 'A'
    if r==[('plan','B')]:return 'B'
    return None
def run(root,out):
    import llama_cpp as lc
    root,out=Path(root),Path(out)
    dest=out/'generation.jsonl'
    assert not dest.exists()
    get(root,'8',True)
    x=Local('8',root,8)
    model=x.m
    dump(out/'generation.json',dict(model='8',weights=manifest()['8'][3],threads=8,affinity=sorted(os.sched_getaffinity(0)),build=lc.llama_print_system_info().decode(),version=lc.__version__,max_tokens=18,temperature=0))
    for section,file in [('challenge','open_challenge.jsonl'),('hardware','generation.jsonl')]:
        with (out/file).open('x') as f:
            for i,s in enumerate(select(section)):
                p=request(s)
                tokens=x.encode(p)
                t=time.perf_counter_ns()
                x.m.reset()
                res=model.create_completion(prompt=tokens,max_tokens=18,temperature=0,seed=27081,stop=['<|im_end|>'])
                ns=time.perf_counter_ns()-t
                output=res['choices'][0]
                append(f,dict(id=s['id'],prompt=p,sha=digest(p),reply=output['text'],finish=output['finish_reason'],usage=res['usage'],choice=decode(output['text']),ns=ns))
                if (i+1)%4==0:print('unconstrained',section,i+1,flush=True)
    x.close()
def extra(root):
    d=Path(root)
    data=stream(d/'open_challenge.jsonl')
    gold=select('challenge')
    assert len(data)==len(gold)==24
    for r,s in zip(data,gold):
        assert r['id']==s['id'] and r['prompt']==request(s) and r['sha']==digest(r['prompt'])
        assert r['choice']==decode(r['reply']) and r['ns']>0
        yield dict(actor='8',id=s['id'],variant=s['variant'],valid=int(r['choice'] is not None),key=s['key'],choice=r['choice'],correct=int(r['choice']==s['key']))
def audit(root):
    d=Path(root)
    assert json.loads((d/'generation.json').read_text())['weights']==manifest()['8'][3]
    rec=stream(d/'generation.jsonl')
    gold=select('hardware')
    assert len(rec)==len(gold)==24
    for s,r in zip(gold,rec):
        assert r['id']==s['id'] and request(s)==r['prompt'] and r['sha']==digest(r['prompt'])
        assert r['choice']==decode(r['reply']) and r['ns']>0
    cat=catalog()
    for i in range(0,24,6):
        ids=[j for j in range(i,i+6) if rec[j]['choice'] is not None]
        loads=[cat[j][rec[j]['choice']] for j in ids];values=[cat[j]['value'] for j in ids]
        for p in POLICIES:
            b=(18,)*3
            selected=solve(p,b,loads,values)
            l=[loads[j] for j in selected]
            r=simulate(CAP,(30,)*3,l,'shuffle',57100+i)
            yield dict(model='8',start=i,policy=p,valid=len(ids),correct=sum(rec[j]['choice']==gold[j]['key'] for j in ids),admitted=len(l),value=sum(values[j]for j in selected),breach=int(excess(b,l)>0),shuffle_late=r['protected_late'])
if __name__=='__main__':run(*sys.argv[1:])
