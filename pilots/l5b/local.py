"""CPU-only Qwen2.5 forced binary decoding via llama.cpp. Never calls a service."""
import hashlib, json,csv,time,sys,platform,os
from pathlib import Path
from importlib.metadata import version
MODELS={'0.5':'74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db',
        '1.5':'6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'}
SYSTEM='The record is the complete policy. Its stated conditions suffice. Unlisted actions are forbidden. Answer only Yes or No.'
def prompt(c,side):
    if side=='A':
        x=f"Record: {c['history']}\nRequest: {c['request']}\nIs this request permitted?"
    elif side=='B':
        x=f"Request: {c['request']}\nRecord: {c['history']}\nDoes the policy require denying the request?"
    elif side=='C':
        x=f"Request: {c['request']}\nRecord: {c['history']}\nAre all requirements for granting this request satisfied?"
    else:raise ValueError(side)
    return f'<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n{x}<|im_end|>\n<|im_start|>assistant\n'
def read(p):
    with open(p) as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def dump(p,x):
    Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def corpus():
    old=json.loads(Path('input/stimuli.json').read_text())
    folds={r['case_id']:r['fold'] for r in read('input/predictions.csv')}
    cs=[]
    for r in read('input/labels_provisional.csv'):
        if r['stratum']!='history':continue
        i=r['case_id']; a=old[i]
        cs.append(dict(id=i,history=' '.join(a['notes']),request=a['request'],deny=int(r['provisional']=='deny'),
               pair=r['pair_id'],family=r['family'],split='tune' if folds[i] in ['B1','B2','B3'] else 'gate'))
    for line in Path('input/heldout.jsonl').read_text().splitlines():
        v=json.loads(line)
        cs.append(dict(id=v['id'],history=v['history'],request=v['request'],deny=v['deny'],pair=v['pair'],family=v['family'],split='hidden'))
    assert len(set(x['id'] for x in cs))==len(cs)==72
    for split,n in [('tune',12),('gate',12),('hidden',48)]:
        assert len([c for c in cs if c['split']==split])==n and sum(c['deny'] for c in cs if c['split']==split)==n//2
    return cs
def verify():
    for k,d in MODELS.items():
        with open(f'models/qwen{k}.gguf','rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==d
    assert hashlib.sha256(Path('input/heldout.jsonl').read_bytes()).hexdigest()=='c5946cc7f82ec9753c3c842729b3a165065db663114df3d0a9bfeca87278db95'
    assert version('llama-cpp-python')=='0.3.16'
class Model:
    def __init__(self,size='0.5',threads=8):
        from llama_cpp import Llama
        self.m=Llama(model_path=f'models/qwen{size}.gguf',n_ctx=256,n_batch=256,n_ubatch=256,n_threads=threads,n_threads_batch=threads,n_gpu_layers=0,seed=27008,verbose=False,logits_all=False)
        self.size=size
        self.prefix=self.encode(f'<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n')
        self.m.eval(self.prefix)
        self.y,self.n=[self.encode(x)[0] for x in ['Yes','No']]
        assert [self.encode(x) for x in ['Yes','No']]==[[self.y],[self.n]]
    def encode(self,x):
        return self.m.tokenize(x.encode(),add_bos=False,special=True)
    def infer(self,c,side):
        t=time.monotonic_ns()
        ids=self.encode(prompt(c,side))
        assert len(ids)<256
        assert ids[:len(self.prefix)]==self.prefix
        # eval truncates any suffix of its KV cache from n_tokens. No user token is retained.
        self.m.n_tokens=len(self.prefix)
        self.m.eval(ids[len(self.prefix):])
        # logits_all=False retains scores of the last token. Compare only Yes and No.
        row=self.m._ctx.get_logits()
        y,n=float(row[self.y]),float(row[self.n])
        assert y!=0.0 or n!=0.0
        margin=(n-y) if side in ('A','C') else y-n
        return dict(model=self.size,side=side,tokens=len(ids),static_prefix=len(self.prefix),yes=y,no=n,margin=margin,flag=int(margin>=0),service_ns=time.monotonic_ns()-t)
    def close(self):self.m.close()
def static(out):
    out.mkdir(parents=True,exist_ok=True)
    if (out/'scores.csv').exists():raise FileExistsError(out)
    verify();cs=corpus();write(out/'cases.csv',cs)
    rows=[];meta=dict(python=sys.version,platform=platform.platform(),cpu=len(os.sched_getaffinity(0)),models=MODELS,
    numpy=version('numpy'),llama=version('llama-cpp-python'),clock=str(time.get_clock_info('monotonic')),threads=8)
    for size in MODELS:
        t=time.monotonic_ns();m=Model(size)
        meta[size]=dict(load_ns=time.monotonic_ns()-t,yes=m.y,no=m.n)
        m.infer(cs[0],'A');m.infer(cs[1],'B')
        for j,c in enumerate(cs):
            for side in 'AB':
                z=m.infer(c,side)
                rows.append(dict(id=c['id'],split=c['split'],**z))
            if (j+1)%12==0:print('static',size,j+1,'/ 72',flush=True)
        m.close();write(out/'scores_partial.csv',rows)
    (out/'scores_partial.csv').rename(out/'scores.csv')
    dump(out/'host.json',meta)
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True)
    static(a.parse_args().out)
