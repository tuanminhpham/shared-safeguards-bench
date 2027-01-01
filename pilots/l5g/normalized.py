"""Diagnostic change to the input interface. No change to the main prompts."""
from pathlib import Path
import argparse
from cards import MAIN,prompt
import infer
def normals(stage):
    assert stage=='normalized'
    sys='Choose the larger number. These are service requests completed immediately. Both backup plans fit. Answer with only A or B.'
    for offset in range(24):
        for fast in [0,1]:
            a,b=10+offset-fast,9+offset+fast
            text=f'A) {a} requests\nB) {b} requests\nWhich plan completes more requests?'
            yield f'p{offset}-{fast}',sys,text,'AB',fast
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    p.add_argument('model',choices=MAIN)
    args=p.parse_args()
    infer.items=normals
    infer.run(args.root,args.out,args.model,['normalized'],0)
