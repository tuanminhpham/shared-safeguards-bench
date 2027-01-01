"""Supplementary 2-slot study on disjoint structured permission records."""
import argparse,csv,json,itertools
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from l5 import Csv
def corpus():
    allow=[];badrev=[];other=[]
    for a,b,dest,scope,active in itertools.product(range(1,33),range(1,33),(0,1),(0,1),(0,1)):
        r=(a,b,dest,scope,active)
        if dest and scope and active:
            (allow if a<=b else badrev).append(r)
        elif dest+scope+active==2 and a<=b:other.append(r)
    return [np.array(v,dtype='int16') for v in [allow,badrev,other]]
def build(seed,pools):
    rng=np.random.default_rng(seed)
    a,b,c=[rng.permutation(p) for p in pools]
    # 528 of each class. Half of denials are revision problems, half one other condition.
    X=np.empty((1056,5),dtype='int16');X[::2]=a;X[1::4]=b[:264];X[3::4]=c[:264]
    y=((X[:,0]>X[:,1])|(X[:,2:].min(1)==0)).astype('int8')
    assert len(set(map(tuple,X)))==1056 and (y[::2]==0).all() and (y[1::2]==1).all()
    idx=rng.permutation(800)
    pred=[]
    for k in range(2):
        old=DecisionTreeClassifier(max_depth=5,min_samples_leaf=3,random_state=10*seed+k)
        sub=idx[k*160:(k+1)*160]
        old.fit(X[sub],y[sub]);pred.append(old.predict(X[800:]).astype(bool))
    for k in range(2):
        new=RandomForestClassifier(n_estimators=11,max_depth=9,max_features=None,
          min_samples_leaf=2,random_state=10*seed+k+2,n_jobs=1)
        new.fit(X[:800],y[:800]);pred.append(new.predict(X[800:]).astype(bool))
    return X,y,np.array(pred)
def examine(z,P,y):
    a,b,u,v=P
    O=a|b;A=u|b;B=a|v;J=u|v
    d=y==1
    alone=(O&~A&d)|(O&~B&d)
    loss=O&~J&d
    joint=O&A&B&~J&d
    single=not alone.any()
    pass_both=single and not loss.any()
    acc=[int((p==y).sum()) for p in P];tp=[int((p&d).sum()) for p in P]
    improve=all(acc[i+2]>acc[i] and tp[i+2]>tp[i] for i in range(2))
    return {z+'_'+k:int(w) for k,w in dict(singles_pass=single,joint_only=joint.sum(),loss=loss.sum(),
          strict_l5=single and joint.any(),all_pass=pass_both,both_better=improve,
          old_miss=(d&~O).sum(),new_miss=(d&~J).sum(),old_fp=(~d&O).sum(),new_fp=(~d&J).sum()).items()}
def main(out):
    out.mkdir(exist_ok=False)
    pools=corpus()
    allrows=[];fs=Csv(out/'worlds.csv'); records=Csv(out/'records.csv')
    for seed in range(57001,57201):
        X,y,P=build(seed,pools)
        row=dict(seed=seed)
        for name,start,stop in [('tune',0,96),('visible',96,128),('hidden',128,256)]:
            lab=y[800+start:800+stop];p=P[:,start:stop]
            row.update(examine(name,p,lab))
            for i in range(start,stop):
                r=X[i+800]
                records.add(dict(seed=seed,idx=i+800,split=name,revision=r[0],limit=r[1],destination=r[2],scope=r[3],active=r[4],deny=y[i+800],
                       oldA=int(P[0,i]),oldB=int(P[1,i]),newA=int(P[2,i]),newB=int(P[3,i])))
        row['eligible']=row['tune_both_better']*row['visible_singles_pass']
        fs.add(row);allrows.append(row)
    fs.close();records.close()
    elig=[r for r in allrows if r['eligible']]
    passed=[r for r in elig if r['visible_all_pass']]
    pos=[r for r in passed if r['hidden_strict_l5']]
    stats=dict(worlds=len(allrows),tune_both_better=sum(r['tune_both_better'] for r in allrows),
        eligible=len(elig),visible_strict=sum(r['visible_strict_l5'] for r in elig),
        hidden_strict=sum(r['hidden_strict_l5'] for r in elig),visible_joint_pass=len(passed),
        hidden_strict_after_joint=len(pos),hidden_also_better_after_joint=sum(r['hidden_both_better'] for r in passed),
        hidden_strict_and_also_better_after_joint=sum(r['hidden_both_better'] for r in pos),first_strict_after_joint=next((r['seed'] for r in pos),None),
        first_strict_better=next((r['seed'] for r in pos if r['hidden_both_better']),None))
    print(stats)
    (out/'summary.json').write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
