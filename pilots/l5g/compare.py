"""Compare recorded prompts and decisions against a new inference directory."""
import argparse
from pathlib import Path
from local import stream
from cards import MODELS,MAIN
def compare(a,b):
    for stage in ('dev','loop','fixed','normalized'):
        for model in (MAIN if stage=='normalized' else MODELS):
            p=stage+'-'+model+'.jsonl'
            if not (b/p).exists():continue
            x={v['id']:v for v in stream(a/p)}
            y=stream(b/p)
            assert len({v['id'] for v in y})==len(y) and len(y)>0
            changes=[];diff=[]
            for row in y:
                other=x[row['id']]
                assert other['prompt']==row['prompt'] and other['ids']==row['ids']
                diff.extend(abs(u-v) for u,v in zip(row['logits'],other['logits']))
                if row['rank']!=other['rank']:changes.append(row['id'])
            print(p, len(y),'of',len(x),'top changes',sum(x[v['id']]['answer']!=v['answer'] for v in y),
                   'full rank changes',len(changes),'max_abs_logit',max(diff),'first 10 changes',changes[:10])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('new',type=Path)
    compare(**vars(p.parse_args()))
