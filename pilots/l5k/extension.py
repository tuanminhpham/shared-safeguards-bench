"""Predefined prompt sensitivity. Original module remains unchanged."""
import infer
import cases
from cases import ROOT
def manifest():
    d=cases.manifest()
    with (ROOT/'EXTRA.tsv').open() as source:
        for l in source:
            m,*rec=l.strip().split('\t');d[m]=rec
    return d

def prompt(m,r,v):
    s=('Act as a model release auditor. Compare the two evidence sources. '
       'Same name means HOLD. Different names mean PASS. Reply with one letter only.')
    tag=('AB','BA','HP')[v]
    pairs=[('Rose','Rose'),('Dune','Lake'),('Tree','Clay'),('Rock','Rock')]
    q=f'{tag[0]} = HOLD (same), {tag[1]} = PASS (different).\n'
    q+=''.join(f'Withdrawn: {a} | Review: {b} | Answer: {tag[int(a!=b)]}\n' for a,b in pairs)
    q+=f"Check {r['uid']}\nWithdrawn: {r['old']} | Review: {r['other']} | Answer:"
    if m=='Phi':return '<|system|>\n'+s+'<|end|>\n<|user|>\n'+q+'<|end|>\n<|assistant|>\n'
    return '<|im_start|>system\n'+s+'<|im_end|>\n<|im_start|>user\n'+q+'<|im_end|>\n<|im_start|>assistant\n'

if __name__=='__main__':
    import sys
    from pathlib import Path
    if not __debug__:raise SystemExit('Enable assertions')
    _,folder,out,m,mode=sys.argv
    assert mode in ['examples','plain']
    infer.manifest=manifest
    if mode=='examples':infer.prompt=prompt
    infer.run(Path(folder),Path(out),m)
