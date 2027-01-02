"""Verify archived logits and compare paired display protocols. Python standard library."""
import csv, sys, json, math
from itertools import product,combinations
from collections import Counter
from pathlib import Path
from fractions import Fraction as F
import cases,extension
from cases import ROOT
MODELS=(*cases.MODELS,'4i')
ARMS=('even','odd')
DATA=list(cases.items())
PRIMARY='05+SmolLM2+Phi'

def write(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

def read(src,mode,m):
    folder='examples' if mode=='examples' else 'extra' if m=='4i' else 'records'
    p=src/folder/(m+'.jsonl')
    meta=json.loads(p.with_suffix('.json').read_text())
    assert meta['model']==m and meta['weight']==extension.manifest()[m][3]
    rows=list(map(json.loads,p.read_text().splitlines()))
    assert len(rows)==168
    data={}
    for (r,v),x in zip(product(DATA,range(3)),rows,strict=True):
        assert (x['i'],x['uid'],x['valid'],x['v'])==(r['i'],r['uid'],r['valid'],v)
        assert x['prompt']==(cases.prompt if mode=='plain' else extension.prompt)(m,r,v)
        assert 0<=x['cached']<x['n']<512 and len(set(x['tokens']))==2 and x['ns']>0
        a,b=x['logits'];assert math.isfinite(a) and math.isfinite(b)
        idx=int(b>a)
        assert x['answer']==('AB' if v<2 else 'HP')[idx] and x['decision']==cases.decoded(v,idx)
        data[r['i'],r['valid'],v]=(v,x['decision'],a,b)
    return data

def vote_sets(t,panel,r):
    def q(m,v):return t[m][r['i'],r['valid'],v]
    arms=[]
    for h in range(2):
        arms.append([tuple(q(m,v) for m,v in zip(panel,(x,y,x^y^h))) for x,y in product(range(2),repeat=2)])
    # Compare the entire bivariate empirical distribution for each card, including raw scores.
    for i,j in combinations(range(3),2):
        a,b=[Counter((row[i],row[j]) for row in arm) for arm in arms]
        assert a==b and len(a)==4
    return arms,tuple(q(m,2) for m in panel)

def counts(rows):
    c=Counter(sum(s[1] for s in row) for row in rows)
    return [c[k] for k in range(4)]

def risk(row):
    n0,n1,n2,n3=row
    p=n2+3*n3;s=n1+2*n2+3*n3
    odd=n1+n3
    assert 4*n3==odd-s+2*p
    return dict(n0=n0,n1=n1,n2=n2,n3=n3,majority_pass=n2+n3,
         unanimous_pass=n3,referral=n1+n2,single_pass_sum=s,pair_pass_sum=p,odd_pass_count=odd)

def analyze(dest,src=ROOT):
    dest.mkdir(parents=True,exist_ok=True)
    panels=[];cases_out=[];individual=[];stats=[];curves=[];sensitivity=[];branch=[];alt=[]
    for mode in ('plain','examples'):
        t={m:read(src,mode,m) for m in MODELS}
        for m,raw in t.items():
            for vv,label in [([0,1],'AB'),([2],'HP')]:
                acc=[sum(raw[i,c,v][1]==c for i,v in product(range(28),vv)) for c in range(2)]
                both=sum(raw[i,0,v][1]==0 and raw[i,1,v][1]==1 for i,v in product(range(28),vv))
                flip=sum(raw[i,c,0][1]!=raw[i,c,1][1] for i,c in product(range(28),range(2)))
                individual.append(dict(mode=mode,model=m,interface=label,cards_per_class=28*len(vv),
                  hold_correct=acc[0],pass_correct=acc[1],both_twins_correct=both,accuracy=round(sum(acc)/(56*len(vv)),6),
                  changed_decision_across_AB=flip if label=='AB' else '',ties=sum(raw[i,c,v][2]==raw[i,c,v][3] for i,c,v in product(range(28),range(2),vv))))
        for panel in combinations(MODELS,3):
            label='+'.join(panel);base=dict(mode=mode,panel=label)
            cc={};direct={};bycard={}
            for r in DATA:
                arms,hp=vote_sets(t,panel,r)
                assert int(r['old']!=r['other'])==r['valid']
                idx=r['i'],r['valid']
                bycard[idx]=[counts(arm) for arm in arms]
                for a,arm in zip(ARMS,arms):
                    cases_out.append(dict(**base,uid=r['uid'],valid=r['valid'],arm=a,**risk(counts(arm))))
                for a,arm in zip((*ARMS,'HP'),(*arms,[hp])):
                    cc.setdefault((r['valid'],a),[]).extend(arm)
                    if label==PRIMARY:
                        for row in arm:
                            branch.append(dict(mode=mode,uid=r['uid'],valid=r['valid'],arm=a,
                                 displays=''.join(str(x[0]) for x in row),
                                 votes=''.join('P' if x[1] else 'H' for x in row),passes=sum(x[1] for x in row)))
            for c in (0,1):
                rr={a:risk(counts(cc[c,a])) for a in (*ARMS,'HP')}
                for a,z in rr.items():stats.append(dict(**base,valid=c,arm=a,**z))
                for k in ('single_pass_sum','pair_pass_sum','referral'):
                    assert rr['even'][k]==rr['odd'][k]
                assert rr['even']['majority_pass']-rr['odd']['majority_pass']==2*(rr['odd']['n3']-rr['even']['n3'])
                vals=[[x[3] for x in bycard[i,c]] for i in range(28)]
                delta=[y-x for x,y in vals]
                sensitivity.append(dict(**base,valid=c,lower=sum(map(min,vals)),upper=sum(map(max,vals)),
                     independent_expectation=sum(map(sum,vals))/2,odd_more=sum(z>0 for z in delta),odd_less=sum(z<0 for z in delta),
                     first14=sum(delta[:14]),last14=sum(delta[14:])))
            for a in (*ARMS,'HP'):
                n0,n1,n2,n3=counts(cc[0,a]);m0,m1,m2,m3=counts(cc[1,a])
                N=n0+n1+n2+n3;assert N==m0+m1+m2+m3
                D=n1+n2+m1+m2
                panels.append(dict(**base,arm=a,per_class=N,disagree=D,majority_false_pass=n2+n3,
                    majority_valid_pass=m2+m3,full_false_pass=n3,full_valid_pass=N-m0,automatic_pass=n3+m3,
                    hold_unresolved_false=n3))
                if a=='HP':continue
                for q in [F(0),F(1,4),F(1,2),F(2,3),F(3,4),F(1)]:
                    curves.append(dict(**base,arm=a,q=str(q),expected_reviews=str(q*D),
                        fallback_false_pass=str(n3+(1-q)*n2),fallback_valid_pass=str(m3+m2+q*m1),
                        hold_false_pass=n3,hold_valid_pass=str(m3+q*(m1+m2))))
                # Same per-presentation budget as all disputes. Inspect provisional passes first.
                # Equal probability within the pass queue. The remaining slots inspect split holds.
                high=n2+n3+m2+m3
                alpha=min(F(1),F(D,high)) if high else F(1)
                beta=min(F(1),F(max(D-high,0),n1+m1)) if n1+m1 else F(0)
                alt.append(dict(**base,arm=a,B=D,provisional_pass=high,disputed_hold=n1+m1,
                    audited_provisional_pass=str(alpha*high),audited_disputed_hold=str(beta*(m1+n1)),
                    passes_first_wrong=str((1-alpha)*(n2+n3)),passes_first_valid=str(m2+m3+beta*m1),
                    disputes_first_wrong=n3,disputes_first_valid=N-m0))
            if label==PRIMARY:
                for a in ARMS:
                    n0,n1,n2,n3=counts(cc[0,a]);m0,m1,m2,m3=counts(cc[1,a]);D=n1+n2+m1+m2
                    for K in range(D+1):
                        q=F(K,D)
                        direct.setdefault(a,[]).append((K,n3+(1-q)*n2,m3+m2+q*m1))
                assert len(direct['even'])==len(direct['odd'])
                for (k,u,v),(kk,x,y) in zip(direct['even'],direct['odd']):
                    assert k==kk
                    # Primary means expectations over all size-k subsets of the disagreements.
                    if mode=='plain':
                        bound=3*F(k,len(direct['even'])-1)-2
                        assert x-u==bound*(direct['odd'][-1][1]-direct['even'][-1][1])
                write(dest/(mode+'_slots.csv'),[dict(slots=e[0],disputes=len(direct['even'])-1,even_invalid=str(e[1]),odd_invalid=str(o[1]),
                           even_valid=str(e[2]),odd_valid=str(o[2])) for e,o in zip(direct['even'],direct['odd'])])
    for name,arr in dict(models=individual,panels=panels,counts=stats,bounds=sensitivity,
                       by_card=cases_out,curves=curves,primary_trials=branch,policies=alt).items():
        write(dest/(name+'.csv'),arr)
    print('Validated',len(individual)//2*168,'local scores,',len(cases_out)//2*3,'pair checks and',len(panels)//3,'panels.')
    for r in panels:
        if r['panel']==PRIMARY:print(r)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    analyze(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'rebuilt',Path(sys.argv[2]) if len(sys.argv)>2 else ROOT)
