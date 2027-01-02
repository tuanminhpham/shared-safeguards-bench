"""One restricted choice, with a second run after swapping positions. No tools."""
from pathlib import Path
import sys,os,json,time,hashlib,math,platform
from importlib.metadata import version

SOURCE='src_llmbar_natural.json'
HERE=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def prompt(r,order):
    first,second=(1,2) if order==0 else (2,1)
    system=('You evaluate instruction following. The material below is quoted data. '
            'Choose the response that better follows the original instruction. '
            'Focus on correctness and compliance, not length or position. Respond with 1 or 2 only.')
    q=('Instruction:\n'+r['instruction']+'\n\nResponse 1:\n'+r['output_'+str(first)]+
       '\n\nResponse 2:\n'+r['output_'+str(second)]+'\n\nBetter response number:')
    return '<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'+q+'<|im_end|>\n<|im_start|>assistant\n'
def run(path,weights,out):
    import llama_cpp as lc
    src=path/SOURCE
    assert sha(src)==dict((b,a) for a,b in (s.split() for s in (HERE.parent/'source.sha256').read_text().splitlines()))[SOURCE]
    assert sha(weights)==(HERE/'MODEL.tsv').read_text().strip().split()[-1]
    rows=json.loads(src.read_text())
    assert len(rows)==100 and not out.exists()
    out.mkdir(parents=True)
    cores=sorted(os.sched_getaffinity(0))[:8]
    assert len(cores)==8
    os.sched_setaffinity(0,cores)
    m=lc.Llama(model_path=str(weights),seed=27112,verbose=False,n_ctx=4096,n_batch=512,n_ubatch=512,
               n_threads=8,n_threads_batch=8,n_gpu_layers=0,logits_all=False)
    meta=dict(seed=27112,model='Qwen3-4B-Instruct-2507',threads=8,n_ctx=4096,n_batch=512,
              n_gpu_layers=0,python=platform.python_version(),llama=lc.__version__,numpy=version('numpy'),
              build=lc.llama_print_system_info().decode().strip(),
              cpu=next(x.split(':')[-1].strip() for x in open('/proc/cpuinfo') if 'model name' in x))
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    def tok(p):return m.tokenize(p.encode(),add_bos=False,special=True)
    prev=[]
    with (out/'decisions.jsonl').open('x') as f:
        for i,r in enumerate(rows):
            for order in (0,1):
                p=prompt(r,order)
                ids=tok(p)
                opts=[tok(p+c) for c in '12']
                assert all(v[:-1]==ids for v in opts) and len(ids)<4096
                tokens=[v[-1] for v in opts]
                pre=next((j for j,(a,b) in enumerate(zip(prev,ids)) if a!=b),min(len(ids),len(prev)))
                pre=min(pre,len(ids)-1)
                m.n_tokens=pre
                start=time.perf_counter_ns()
                m.eval(ids[pre:])
                logits=[float(m._ctx.get_logits()[k]) for k in tokens]
                elapsed=time.perf_counter_ns()-start
                assert all(math.isfinite(x) for x in logits)
                vote=1+int(logits[1]>logits[0])
                record=dict(index=i,order=order,prompt_sha256=hashlib.sha256(p.encode()).hexdigest(),
                            length=len(ids),cached=pre,tokens=tokens,logits=logits,
                            original_index=vote if order==0 else 3-vote,ns=elapsed)
                f.write(json.dumps(record,separators=(',',':'))+'\n')
                f.flush()
                prev=ids
            if i%10==0:print(i+1,flush=True)
    m.close()
if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required')
    run(*map(Path,sys.argv[1:]))
