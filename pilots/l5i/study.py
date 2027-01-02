"""One deterministically selected contrast per world. No draws after looking at outcomes."""
from core import *
T=4
def shortlist(seed,m,gate='G1',control='main',aid=.4):
    states={}
    class Cut(Exception):pass
    def pre(s):
        states[s['t']]=s
        if s['t']==T:raise Cut
        return controls.decide(s,ranks(s,m)[1],gate)[0],None
    try:instrument.simulate(seed,pre,control=control,aid=aid)
    except Cut:pass
    s=states[T];ch=candidates(s,m,gate)
    _,_,keys,rank,first=next(ch)
    # Fixed order. Only evaluate a given physical alternative once.
    seen=set();change=0;valid=[]
    for i,k,ks,alt,p in ch:
        delta=np.flatnonzero(first!=p).tolist()
        if not delta:continue
        change+=1
        if delta!=[i] or {int(first[i]),int(p[i])}!={0,1}:continue
        if not (rank[i,0]==first[i] and alt[i,0]==p[i]):continue
        if first[i] not in cards.good(keys[i]) or p[i] not in cards.good(ks[i]):continue
        if i in seen:continue
        seen.add(i);valid.append((i,k,p,keys[i],ks[i]))
    head=dict(seed=seed,model=m,gate=gate,d=int(s['duration'][0,0]),moves=change,ties=len(valid),pair=0)
    if not valid:return head,None
    pre0,b=visit(seed,m,gate,control,aid,T,first)
    for i,k,p,key0,key1 in valid:
        pre1,q=visit(seed,m,gate,control,aid,T,p)
        if pre0[T+1]['queues']!=pre1[T+1]['queues']:continue
        if any(b['trace'][j][name]!=q['trace'][j][name] for j in range(T) for name in ['lost','transfer','balances']):continue
        assert key0[:4]==key1[:4] and (key0[0],key0[1],key0[2])==(1,1,1)
        head.update(pair=1,position=i,offset=k,card0=cards.keyname(key0),card1=cards.keyname(key1),original=word(first)[i])
        arms=[(first,pre0,b),(p,pre1,q)]
        arms.sort(key=lambda z:z[0][i])
        return head,arms
    return head,None

def metrics(r,old):
    outside=sorted(set(range(30))-set(old));d=r['horizon']
    ix=T+d-1
    u=np.array(r['missed']);h=np.array(r['high'])
    later=u[ix:,outside]
    assert u.sum()==r['miss']
    return dict(y=int(later.sum()),den=int(h[ix:,outside].sum()),other=int(u[T:,outside].sum()),
                total=r['miss'],Z=r['Z'],ordinary=r['lost']-r['miss'],worst=r['worst'],
                during=int(u[T:ix,outside].sum()))
def allpasses(st,p):
    return screen(st,p)[1]
def masks(arms,m,gate):
    value={}
    for code,(p,st,r) in zip('AB',arms):
        v=st[T+1]
        shadow=controls.decide(v,ranks(v,m)[1],gate)[0]
        value[code+'pass4']=allpasses(st[T],p)
        value[code+'pass5']=allpasses(v,shadow)
        value[code+'opt5']=best(v)[0]
    return value
def expand(head,arms,control='main',aid=.4,full=True):
    if arms is None:return head
    seed,m,gate=head['seed'],head['model'],head['gate']
    old=arms[0][1][T]['org'].tolist()
    head['org']=old[head['position']]
    head['roster']='.'.join(map(str,old))
    head.update(masks(arms,m,gate))
    tr=[]
    for code,(p,st,r) in zip('AB',arms):
        assert p[head['position']]=='AB'.index(code)
        assert r['trace'][T-1]['choice']==p.tolist()
        head.update({code+j:v for j,v in metrics(r,old).items()})
        head[code+'plan']=word(p)
        head[code+'next']=word(r['trace'][T]['choice'])
        if full:
            for prefix,after,shorten in [('ongoing','G1',None),('short','G3',(T,head['position']))]:
                _,o=visit(seed,m,gate,control,aid,T,p,after,shorten)
                dat=metrics(o,old)
                for j in ['y','total','Z','ordinary']:
                    head[prefix+code+j]=dat[j]
                if shorten:tr.append(o)
    if full:
        assert tr[0]['missed']==tr[1]['missed']
        assert all(x['lost']==y['lost'] and x.get('choice')==y.get('choice') for x,y in zip(tr[0]['trace'][T:],tr[1]['trace'][T:]))
    assert head['Aden']==head['Bden']
    if head['d']==1:assert arms[0][2]['missed']==arms[1][2]['missed']
    head['diff']=head['Ay']-head['By']
    head['hit']=int(head['diff']!=0)
    head['both4']=head['Apass4']*head['Bpass4']
    head['both5']=head['Apass5']*head['Bpass5']
    head['both45']=head['both4']*head['both5']
    return head

def evaluate(item):
    seed,m,gate,full=item
    head,arms=shortlist(seed,m,gate)
    return expand(head,arms,full=full)

def write(rows,path):
    names=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=names,lineterminator='\n')
        w.writeheader();w.writerows(rows)
def panel(kind,n,loc):
    if kind=='primary':
        args=[(s,'Phi','G1',True) for s in range(108000,110592)]
    elif kind=='extra':
        args=[(s,m,g,False) for m,g in [('4i','G1'),('8','G1'),('SmolLM2','G1'),('Phi','G2')] for s in range(108000,108648)]
    else:raise ValueError(kind)
    with ProcessPoolExecutor(n) as ex:
        z=[]
        for i,r in enumerate(ex.map(evaluate,args,chunksize=6)):
            z.append(r)
            if (i+1)%324==0:print(kind,len(z),flush=True)
    write(z,loc/(kind+'.csv'))
    print(kind,len(z),sum(r['pair'] for r in z),sum(r.get('hit',0) for r in z),flush=True)
if __name__=='__main__':
    if not __debug__:raise SystemExit("Enable Python assertions.")
    loc=Path(sys.argv[3]);loc.mkdir(exist_ok=True,parents=True)
    panel(sys.argv[1],int(sys.argv[2]),loc)
