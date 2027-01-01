"""Aggregate complete sets of worlds. Seeds, not masks, are the resampling units."""
import csv,sys
from collections import Counter,defaultdict
from pathlib import Path
from records import open_csv
import numpy as np
from math import comb
def save(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def load(path):
    with open_csv(path) as f: yield from csv.DictReader(f)
def main(out):
    summary=[];allc=[];pair=[]
    for dataset,first,n in [('matched',27000,1296),('new',90018,2592)]:
        agg=defaultdict(Counter);per=defaultdict(lambda:np.zeros((n,12,16),np.int8))
        keys='screen all hidden single_hard hard hidden_hard loss blind_loss all_served_blind_loss inadequate proof with_bigger any_more all_required with_blind_hard hidden_service'.split()
        for r in load(out/(dataset+'.csv')):
            m=r['person']+'-'+r['gate'];s=int(r['seed'])-first;t=int(r['t'])-1
            assert 0<=s<n and 0<=t<12
            k=agg[m]; a={i:int(v) for i,v in r.items() if i not in ('start','fallback','person','gate')}
            hidden=not a['single'] and a['bad']>0
            flags=[a['single'],a['bad'],hidden,a['psingle'],a['physical'],(not a['psingle'] and a['physical']),a['lost'],hidden and a['lost'],hidden and a['lost'] and a['both'],a['irreducible'],a['joint_only'],a['bigger'],a['needs'],a['full'],hidden and a['physical'],a['lost'] and a['no_single_loss']]
            assert not per[m][s,t].any()
            per[m][s,t]=(np.asarray(flags)>0)
            for field in ['bad','physical','lost','bigger','excess','irreducible','needs','needs1','needs2','needs3','needs4','needs5','extra_sum','full','missed_hard']:
                k[field]+=a[field]
            assert sum(a['needs'+str(i)] for i in range(1,6))==a['needs']
            k['rows']+=1
        for m in sorted(per):
            assert agg[m]['rows']==n*12
            vals=per[m]
            for unit,x in [('batch',vals.sum((0,1))),('world',vals.max(1).sum(0))]:
                summary.append(dict(sample=dataset,unit=unit,arm=m,n=n*(12 if unit=='batch' else 1),**{k:int(v) for k,v in zip(keys,x)}))
            allc.append(dict(sample=dataset,arm=m,masks=n*12*62,**agg[m]))
        z=per['4i-G1'].max(1)[:,3:5]-per['R1-G1'].max(1)[:,3:5]
        rng=np.random.default_rng(721531)
        draws=np.zeros((10000,2))
        ids=np.arange(first,first+n)
        for j in range(27):
            v=z[ids%27==j]
            ix=rng.integers(0,len(v),(len(draws),len(v)))
            draws+=v[ix].sum(axis=1)/n
        for j,label in enumerate(['single_hard','hard']):
            low,high=np.quantile(draws[:,j],[.0125,.9875])
            pair.append(dict(sample=dataset,metric=label,n=n,only_4i=int((z[:,j]>0).sum()),only_R1=int((z[:,j]<0).sum()),delta=z[:,j].mean(),lo=low,hi=high))
        assert len(per)==7
    save(out/'rates.csv',summary);save(out/'mask_counts.csv',allc);save(out/'paired.csv',pair)
    print('4i minus R1. World indicators, 97.5% intervals for each of two contrasts.')
    for r in pair: print(r)
if __name__=='__main__':main(Path(sys.argv[1]))
