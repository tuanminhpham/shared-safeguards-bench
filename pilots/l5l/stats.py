from prepare import *
import numpy as np
import csv
from itertools import product
SEED=270112
B=10000
def write(out,name,rows):
    out.mkdir(exist_ok=True,parents=True)
    with (out/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:format(float(v),'.8f') if isinstance(v,(float,np.floating)) else v for k,v in row.items()})
def array(s):
    return np.frombuffer(s.encode(),dtype=np.uint8).astype(int)-49
def load():
    raw=json.loads(gzip.decompress((ROOT/'data/frozen.json.gz').read_bytes()))
    return [raw[k] for k in DATASETS]
def votes(d,m,p='base'):
    return np.array([array(s) for s in d['predictions'][m][p]])
def triage(d,panel=PANEL,p='base'):
    a=np.array([votes(d,m,p) for m in panel])
    e=a.sum(axis=(0,1))
    return np.minimum(e,2*len(panel)-e),a
def score(d,m=TARGET,p='base'):
    return (votes(d,m,p)==array(d['winner'])).astype(float)
def select(signal,k,low=False):
    # Expected inclusion under a uniformly broken boundary tie.
    assert 0<=k<=len(signal)
    if k==0:return np.zeros(len(signal))
    z=signal if low else -signal
    cut=np.sort(z)[k-1]
    return (z<cut).astype(float)+(z==cut)*(k-(z<cut).sum())/(z==cut).sum()
def combine(items):
    return np.array(items).sum(axis=0)
def outcome(y,z,pct=10,low=False):
    n=len(y);k=n*pct//100;w=select(z,k,low)
    assert abs(w.sum()-k)<1e-8
    return np.array([n,k,y.sum(),np.dot(y,w),(1-k/n)*y.sum()])
def describe(a):
    n,k,c,u,random_c=a
    return dict(n=int(n),omitted=int(k),kept=int(n-k),full=100*c/n,
     displayed=100*(c-u)/(n-k),random=100*random_c/(n-k),delta_pp=100*(c-u-random_c)/(n-k),
     hidden_errors=k-u,flag_error_pct=100*(k-u)/k if k else None,
     correct_kept=c-u,lower=100*(c-u)/n,upper=100*(c-u+k)/n)
def resample(y,z,g,rng,pct=10,B=B):
    # Recompute cutoffs, tie weights and stratum sizes on each bootstrap sample.
    levels=1+int(z.max())
    J=1+max(g)
    c=np.zeros((J,2,levels))
    np.add.at(c[:,0],(g,z),1)
    np.add.at(c[:,1],(g,z),y)
    w=rng.multinomial(J,np.full(J,1/J),size=B)
    tab=(w@c.reshape(J,-1)).reshape(B,2,levels)
    freq=tab[:,0,::-1]; correct=tab[:,1,::-1]
    n=freq.sum(1);k=n*pct//100
    prior=np.cumsum(freq,axis=1)-freq
    fraction=np.clip((k[:,None]-prior)/np.maximum(1,freq),0,1)
    u=(correct*fraction).sum(1);total=correct.sum(1)
    return np.stack([n,k,total,u,(1-k/n)*total],axis=1)
def ci(v):
    n,k,c,u,r=v.T
    d=100*(c-u-r)/(n-k)
    return dict(ci_low=np.quantile(d,.025),ci_high=np.quantile(d,.975))
