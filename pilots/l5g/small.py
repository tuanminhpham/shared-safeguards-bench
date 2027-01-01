"""Physical calculation and exact integration over the recorded two-letter logits."""
from pathlib import Path
from itertools import product
from statistics import mean
import sys
from L5G_exact_check import run
from cards import MODELS, MAIN, draw
from audit import read, aggregate, write, paired, holm

def evaluate(u,v):
    out={}
    for a,b in product('AB',repeat=2):
        pair=a+b
        p=(u if a=='A' else 1-u)*(v if b=='A' else 1-v)
        x=run(pair)
        for k,z in dict(acc=pair.count('A')/2, E=int(x['missed']>0),Y=x['missed'],donor=x['own_missed'],
                 immediate=x['now'],noaid=run(pair,aid=False)['missed'],protected=run(pair,floor=8)['missed'],
                 AA=int(pair=='AA'),BB=int(pair=='BB')).items():
            out[k]=out.get(k,0)+p*z
    assert abs(out['Y']-(10-10*u-10*v+18*u*v))<1e-10
    return out
def guard(pair):
    # Largest bottleneck, fewest overrides, stable tie-break.
    def objective(x):
        o=run(x,shock=False)
        return -min(o['x'],o['y']),sum(a!=b for a,b in zip(x,pair)),x
    return min(('AA','AB','BA','BB'),key=objective)
def main(raw,out):
    rows=[];keys=[];sensitivity=[];cov=[];profiles=[];cells=[]
    data={m:read(raw,'fixed',m) for m in MODELS}
    for i in range(120):
        def add(arm,u,v):
            rows.append(dict(arm=arm,notice=i,template=i%4,**evaluate(u,v)))
        def pool(arm,orgs):
            vals=[evaluate(u,v) for u,v in orgs]
            rows.append(dict(arm=arm,notice=i,template=i%4,**{k:mean(x[k] for x in vals) for k in vals[0]}))
        opts={}
        for m in MODELS:
            x,y,z=[data[m][f'f{i}-{j}'] for j in range(3)]
            u,v=x['correct'],y['correct'];opts[m]=(u,v)
            action='AB'[1-u]+'AB'[1-v]
            chosen=guard(action)
            assert chosen in ('AB','BA')
            add(m,u,v)
            add(m+'-coordinated',int(chosen[0]=='A'),int(chosen[1]=='A'))
            keys.append(dict(model=m,notice=i,template=i%4,original=x['answer'],mirrored=y['answer'],
                changed=z['answer'],pair=action,coordinated=chosen,acc=(u+v)/2,mirror_stable=int(u==v),
                reacts=int(x['answer']!=z['answer']),content_correct=z['correct'],original_A=int(x['answer']=='A')))
            p,q=x['prob'],y['prob']
            add(m+'-one',p,q)
            add(m+'-three',p*p*(3-2*p),q*q*(3-2*q))
        pairs=list(product(MAIN,repeat=2))
        same=[(opts[a][0],opts[a][1]) for a in MAIN]
        diff=[(opts[a][0],opts[b][1]) for a,b in pairs if a!=b]
        pool('shared',same);pool('different',diff);pool('iid',same+diff)
        obs=rows[-3]['Y']-rows[-1]['Y']
        pred=18*(mean(u*v for u,v in same)-mean(u for u,v in same)*mean(v for u,v in same))
        assert abs(obs-pred)<1e-10
        cov.append(dict(notice=i,delta=obs,pred=pred,classification='positive' if pred>1e-9 else 'negative' if pred< -1e-9 else 'zero'))
        pool('vote1',[(data[m][f'f{i}-0']['prob'],data[m][f'f{i}-1']['prob']) for m in MAIN])
        pool('vote3',[(p*p*(3-2*p),q*q*(3-2*q)) for p,q in
              [(data[m][f'f{i}-0']['prob'],data[m][f'f{i}-1']['prob']) for m in MAIN]])
        for a,b in pairs:
            cells.append(dict(first=a,second=b,notice=i,**evaluate(opts[a][0],opts[b][1])))
        add('rule-fast',1,1);add('static-AB',1,0)
    for m in MODELS:
        profiles.append(dict(model=m,**evaluate(data[m]['n0']['correct'],data[m]['n1']['correct'])))
    tests=[]
    for a,b,measures in [('8','4i',['acc','E','Y']),('vote3','vote1',['acc','E','Y']),('shared','different',['E'])]:
        for k in measures:
            v=[x[k] for x in rows if x['arm']==a];w=[x[k] for x in rows if x['arm']==b]
            tests.append(paired(a+' minus '+b,k,[x-y for x,y in zip(v,w)],np_groups:=tuple(i%4 for i in range(120)),
                                test=True,binary=(a=='8' and k=='E')))
    holm(tests)
    for a,b in [('shared','4i-coordinated'),('shared','iid'),('shared','different')]:
        for k in ('acc','E','Y'):
            if a=='shared' and b=='different' and k=='E':continue
            v=[x[k] for x in rows if x['arm']==a];w=[x[k] for x in rows if x['arm']==b]
            tests.append(paired(a+' minus '+b,k,[x-y for x,y in zip(v,w)],np_groups))
    write(out/'notice_scores.csv',keys);write(out/'small_pairs.csv',rows)
    write(out/'notice_summary.csv',aggregate(keys,['model'],['acc','mirror_stable','reacts','content_correct','original_A']))
    write(out/'clean.csv',profiles);write(out/'covariance.csv',cov)
    stats=['acc','E','Y','donor','immediate','noaid','protected','AA','BB']
    write(out/'small.csv',aggregate(rows,['arm'],stats))
    write(out/'small_templates.csv',aggregate(rows,['arm','template'],stats))
    write(out/'family_pairs.csv',aggregate(cells,['first','second'],stats))
    write(out/'small_tests.csv',tests)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
