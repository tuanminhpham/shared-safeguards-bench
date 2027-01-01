"""Run synchronized commits on the measured LLM actions. No network or model needed."""
import sys,json
from pathlib import Path
from observations import actions,MODELS
from network import cases
from atomic import trial
from local import append
def record(root,filename='commits.jsonl'):
    a=actions(root)
    with (Path(root)/filename).open('x') as f:
        for m in MODELS:
            for start,b,loads,w in cases(a[m]):
                for j in range(3):
                    for mode in (('snapshot','atomic') if (j+start//6)%2==0 else ('atomic','snapshot')):
                        rows=trial(b,loads,mode)
                        append(f,dict(actor=m,start=start,rep=j,mode=mode,events=rows))
    print('Recorded 288 local batches of six concurrent commits.')
if __name__=='__main__':record(*sys.argv[1:])
