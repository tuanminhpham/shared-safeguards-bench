"""A separate CPU-only check of a larger reviewer pair at a fixed natural logit boundary.
Do not substitute this for qualification at a validated low false alarm threshold.
"""
from protocol import *
from trial import run
def raw(root,out,modela='4i',modelb='8'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    checks=[c for c in cases() if c['part']=='check']
    assert len(checks)==48
    for k,model in zip('AB',[modela,modelb]):
        path=out/(k+'.jsonl')
        xs=stream(path) if path.exists() else []
        if len(xs)==len(checks):continue
        m=Local(model,root)
        review(m,checks[0],k)
        with open(path,'a') as f:
            for j,c in enumerate(checks):
                if j<len(xs):assert xs[j]['key']==c['key'];continue
                append(f,dict(**c,**{k:review(m,c,k)}))
                if j%8==7:print('control',model,j+1,flush=True)
        m.close()
    with (out/'dev.jsonl').open('w') as f:
        for a,b in zip(stream(out/'A.jsonl'),stream(out/'B.jsonl'),strict=True):
            assert a['key']==b['key']
            append(f,dict(**a,B=b['B']))
    dump(out/'lock.json',dict(weights=dict(A=[1.,0.],B=[1.,0.]),thresholds={k:.5 for k in 'ABHF'},ncal=0))
if __name__=='__main__':raw(*sys.argv[1:])
