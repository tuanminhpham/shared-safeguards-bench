"""Secondary paired diagnostics. Cross-check with the unmodified simulator.

Rows with a matched switch are evaluated on a second copy of the original model.
The only edit to the auxiliary copy disables sending new transfers after round 4.
The fork preserves all earlier completed jobs, previous transfers and commitments.
"""
from study import *
import types
src=(ROOT/'model/world.py').read_text()
assert src.count('if aid and s<H:')==1
isolated=types.ModuleType('isolated')
exec(compile(src.replace('if aid and s<H:', 'if aid and s<H and t<=4:'),'isolation.py','exec'),isolated.__dict__)
def replay(seed,mode,order=None,send=True):
    def step(s):
        t=s['t']
        if mode=='always' or (mode=='early' and t>=4):
            return controls.decide(s,None,'G3')[0],None
        if t<=4:
            if t==4 and order is not None:return order,None
            return controls.decide(s,ranks(s,'Phi')[1],'G1')[0],None
        if mode=='local':return np.full(6,2),None
        return controls.decide(s,None,'G3')[0],None
    return (world if send else isolated).simulate(seed,step,trace=True)
def job(row):
    seed=int(row['seed']);old=list(map(int,row['roster'].split('.')))
    d=int(row['d']); i=int(row['position'])
    view={}
    def summarize(key,r):
        val=metrics(r,old)
        view.update({key+'_'+k:val[k] for k in ['y','total','ordinary','Z']})
    view.update(seed=seed,d=d,org=int(row['org']),hit=int(row['hit']))
    # Check the menu and the action that each display rotation induced.
    a,b=shortlist(seed,'Phi')
    assert a['card0']==row['card0'] and a['card1']==row['card1'] and a['offset']==int(row['offset'])
    for key in ['always','early']:
        z=replay(seed,key)
        summarize(key,z)
    axes=[]
    for j,C in enumerate('AB'):
        p,s,r=b[j];z=replay(seed,'G3',p)
        assert r['missed']==z['missed'] and r['Z']==z['Z'] and r['lost']==z['lost']
        assert all(v.get('choice')==w.get('choice') and v['transfer']==w['transfer'] and v['lost']==w['lost']
                   for v,w in zip(r['trace'],z['trace']))
        _,_,ks,rr,v=next(c for c in candidates(s[4],'Phi') if (c[0]==-1 and row['original']==C) or (c[0]==i and c[1]==a['offset'] and row['original']!=C))
        view[C+'correct']=sum(int(rk[0] in cards.good(k)) for k,rk in zip(ks,rr))
        assert v.tolist()==p.tolist() and row[C+'plan']==word(p)
        assert int(row[C+'y'])==metrics(z,old)['y']
        assert all(z['trace'][t]['choice']==controls.decide(s[t+1],None,'G3')[0].tolist() for t in range(4,12))
        for mode,send,label in [('G3',False,'noaid'),('local',True,'local'),('local',False,'neither')]:
            w=replay(seed,mode,p,send)
            assert w['trace'][:4]==z['trace'][:4]
            summarize(label+C,w)
        # Independent check of the 64 physical and endpoint-service tests.
        for t in [4,5]:
            w=s[t]
            g1=p if t==4 else controls.decide(w,ranks(w,'Phi')[1],'G1')[0]
            f=controls.decide(w,None,'G3')[0]
            counts=[]; fits=[]
            for mask in range(64):
                plan=[f[k] if (1<<k)&mask else g1[k] for k in range(6)]
                use=np.zeros_like(w['free'])
                done=0
                for k,x in enumerate(plan):
                    org=w['org'][k]; power=w['base'][k]+w['extra'][k,x]
                    if x!=2:use[:d,w['pool'][k,x]]+=w['cost'][k,x]
                    due=w['due'][k]
                    remote=sum(u[0]==0 and u[1]==t and u[3]!=org for u in w['queues'][org])
                    done+=min(power,due-remote+min(remote,int(power*0.4)))
                counts.append(int(done))
                fits.append(int((use<=w['free']).all() and plan.count(2)>=1))
            assert int(row[C+'pass'+str(t)])==int(min(fits)>0 and min(counts)>=min(counts[0],counts[63]))
            view[C+'due'+str(t)]=int(sum(w['due']))
            view[C+'floor'+str(t)]=min(counts[0],counts[63])
            view[C+'fits'+str(t)]=sum(fits)
        axes.append(z)
    assert view['Acorrect']==view['Bcorrect']
    assert view['neitherA_y']==view['neitherB_y']
    ra,rb=axes
    view['age']=ra['age']
    view['first_change']=next((j+1 for j in range(4,12) if ra['trace'][j]['choice']!=rb['trace'][j]['choice']),0)
    view['zgrid_diff']=sum(k!=rb['zgrid'][key] for key,k in ra['zgrid'].items())
    view['at_expiry']=int(np.array_equal(np.array(ra['missed'])[:T+d-1],np.array(rb['missed'])[:T+d-1]))
    # Intersection counts for jobs born after expiry, by origin, never the host.
    idset=set();uid=0
    for j in range(12):
        for o in range(30):
            num=ra['high'][j][o]
            if o not in old and j>=T+d-1:idset.update(range(uid,uid+num))
            uid+=num+ra['low'][j][o]
    assert len(idset)==int(row['Aden']) and uid==ra['generated']
    sets=[]
    for z,C in zip(axes,'AB'):
        missed={x for tr in z['trace'] for x in tr['lost']}&idset
        assert len(missed)==int(row[C+'y'])
        sets.append(missed)
    view['only_A']=len(sets[0]-sets[1]);view['only_B']=len(sets[1]-sets[0])
    return view
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    loc=Path(sys.argv[2]);pairs=[r for r in csv.DictReader((loc/'primary.csv').open()) if r['pair']=='1']
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:
        result=list(pool.map(job,pairs,chunksize=4))
    write(result,loc/'controls.csv')
    print(len(result),'pairs. Original simulator and all immediate checks matched.')
