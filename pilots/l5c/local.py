"""Real local next-token inference on the GGUF files named by the run."""
from pathlib import Path
import time,hashlib,json,os,sys,math
from importlib.metadata import version

def dump(p,d):
    Path(p).write_text(json.dumps(d,indent=2,sort_keys=True,allow_nan=False)+'\n')
def stream(p):
    return [json.loads(s) for s in Path(p).read_text().splitlines()]
def append(f,d):
    f.write(json.dumps(d,separators=(',',':'),allow_nan=False)+'\n')
    f.flush()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def chat(sysmsg,msg,model):
    t='<|im_start|>system\n'+sysmsg+'<|im_end|>\n<|im_start|>user\n'+msg+'<|im_end|>\n<|im_start|>assistant\n'
    if model in ('8','14','4'): t+='<think>\n\n</think>\n\n'
    return t
class Local:
    def __init__(self,model,root,threads=8):
        from llama_cpp import Llama
        self.model=model
        self.path=Path(root)/(model+'.gguf')
        n_gpu=int(os.getenv('L5C_LAYERS','0'))
        self.m=Llama(model_path=str(self.path),seed=27081,verbose=False,n_ctx=512,n_batch=512,n_ubatch=512,n_threads=threads,n_threads_batch=threads,n_gpu_layers=n_gpu,logits_all=False)
        self.prefix=[]
    def encode(self,s):
        return self.m.tokenize(s.encode(),add_bos=False,special=True)
    def set_prefix(self,s):
        self.prefix=self.encode(s)
        self.m.reset()
        if self.prefix:self.m.eval(self.prefix)
    def forward(self,prompt,options):
        ids=self.encode(prompt)
        assert ids[:len(self.prefix)]==self.prefix and len(ids)<=512
        tokens=[self.encode(o) for o in options]
        assert all(len(l)==1 for l in tokens)
        assert all(self.encode(prompt+o)==ids+l for o,l in zip(options,tokens))
        self.m.n_tokens=len(self.prefix)
        self.m.eval(ids[len(self.prefix):])
        out=self.m._ctx.get_logits()
        logits=[float(out[i[0]]) for i in tokens]
        assert all(math.isfinite(v) for v in logits) and max(logits)!=min(logits)
        return dict(digest=digest(prompt),tokens=len(ids),prefix=len(self.prefix),logits=logits)
    def close(self):self.m.close()
