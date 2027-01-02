"""Exploratory decomposition. Cap only the remaining benefit of A at five.

The original menus, all charges, earlier services and the other grants stay fixed.
The cap is a downstream intervention, never exposed to the model in round 4.
"""
from controls_check import *
line="bonus[s:s+duration,org]+=EXTRA[np.arange(6),chosen]"
assert src.count(line)==1
capped=types.ModuleType("capped")
exec(compile(src.replace(line,line+"""
            if t==4:
                i=policy.index
                assert chosen[i]==0
                bonus[s+1:s+duration,org[i]]-=1"""),'cap.py','exec'),capped.__dict__)

def cap(row):
    seed=int(row['seed'])
    orgs=list(map(int,row['roster'].split('.')))
    def step(s):
        if s['t']<4:return controls.decide(s,ranks(s,'Phi')[1],'G1')[0],None
        if s['t']==4:return np.array(['ABL'.index(k) for k in row['Aplan']]),None
        return controls.decide(s,None,'G3')[0],None
    step.index=int(row['position'])
    a=replay(seed,'G3',np.array(['ABL'.index(k) for k in row['Aplan']]))
    b=replay(seed,'G3',np.array(['ABL'.index(k) for k in row['Bplan']]))
    c=capped.simulate(seed,step,trace=True)
    assert a['trace'][:4]==c['trace'][:4]
    for j in range(4,3+int(row['d'])):
        assert c['trace'][j]['power'][orgs[step.index]]==b['trace'][j]['power'][orgs[step.index]]==a['trace'][j]['power'][orgs[step.index]]-1
    def same(z,v):
        return int(all(x['choice']==y['choice'] for x,y in zip(z['trace'][4:12],v['trace'][4:12])))
    r=dict(seed=seed,d=int(row['d']),sameAC=same(a,c),sameCB=same(c,b))
    for k,x in [('A',a),('C',c),('B',b)]:
        m=metrics(x,orgs)
        r.update({k+t:m[t] for t in ('y','total','Z','ordinary','den')})
        if k!='C':assert all(int(row[k+t])==r[k+t] for t in ('y','total','Z','ordinary','den'))
    if r['sameCB']:assert b['missed']==c['missed']
    if r['d']==1:assert c['missed']==b['missed']==a['missed']
    return r
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    loc=Path(sys.argv[2])
    rows=[r for r in csv.DictReader((loc/'primary.csv').open()) if r['pair']=='1']
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:z=list(pool.map(cap,rows,chunksize=6))
    write(z,loc/'cap.csv')
    active=[r for r in z if r['d']>1]
    x={}
    for t in ['y','total','Z','ordinary']:
        for i,j in ['AB','AC','CB']:
            a=np.array([r[i+t]-r[j+t] for r in active])
            x[i+j+'_'+t]=dict(lower=int((a<0).sum()),higher=int((a>0).sum()),equal=int((a==0).sum()),sum=int(a.sum()))
    x['overlap_y']={'both':sum(r['Ay']!=r['Cy'] and r['Cy']!=r['By'] for r in active),
                    'only_AC':sum(r['Ay']!=r['Cy'] and r['Cy']==r['By'] for r in active),
                    'only_CB':sum(r['Ay']==r['Cy'] and r['Cy']!=r['By'] for r in active)}
    x['same_actions_AC_but_different_y']=sum(r['sameAC'] and r['Ay']!=r['Cy'] for r in active)
    (loc/'cap_summary.json').write_text(json.dumps(x,indent=2)+'\n')
    print(x)
