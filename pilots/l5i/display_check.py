"""Exploratory fixed, fleet-wide rotation with no search over offices or offsets.

Use 1,296 further seeds. A single release changes all six menus in round 4.
We also replay two menu-independent alternatives for this round. All policies
use Phi/G1 up to and including round 3 and G3 from round 5.
"""
from study import *

def trial(seed):
    class Cut(Exception):pass
    def prior(s):
        if s['t']==4:
            st.append(s)
            raise Cut
        return controls.decide(s,ranks(s,'Phi')[1],'G1')[0],None
    st=[]
    try:world.simulate(seed,prior)
    except Cut:pass
    s=st[0]
    orig,rk=ranks(s,'Phi')
    rot=[(*k[:4],(k[4]+1)%3) for k in orig]
    alt=np.array([table('Phi')[cards.keyname(k)]['order'] for k in rot])
    def good(cards0,order):
        return ''.join(str(int(r[0] in cards.good(k))) for k,r in zip(cards0,order))
    initial=good(orig,rk)
    changed=good(rot,alt)
    u=controls.decide(s,rk,'G1')[0]
    v=controls.decide(s,alt,'G1')[0]
    plans=[u,v,controls.decide(s,controls.rule(s,'R1'),'G1')[0],controls.decide(s,None,'G3')[0]]
    row=dict(seed=seed,d=int(s['duration'][0,0]),initial=initial,rotated=changed,
             same_accuracy=int(initial==changed),switches=int(sum(u!=v)))
    orgs=s['org'].tolist()
    visited={}
    for label,p in zip(['orig','rot','rule','early'],plans):
        if word(p) not in visited:visited[word(p)]=visit(seed,'Phi',cut=4,sub=p)
        states,r=visited[word(p)]
        if label=='orig':first=states,r
        if label=='rot':
            a=first[1]['trace'][3];b=r['trace'][3]
            row['matched_history']=int(first[0][5]['queues']==states[5]['queues'] and all(a[j]==b[j] for j in ('transfer','balances','lost')))
        row[label+'_plan']=word(p)
        row.update({label+'_'+k:t for k,t in metrics(r,orgs).items() if k in ['y','den','total','ordinary','Z']})
    row['changed_y']=int(row['orig_y']!=row['rot_y'])
    row['changed_Z']=int(row['orig_Z']!=row['rot_Z'])
    assert row['orig_den']==row['rot_den']==row['rule_den']==row['early_den']
    if not row['switches'] or (row['d']==1 and row['matched_history']):
        assert not row['changed_y'] and not row['changed_Z']
    return row

def describe(rows):
    a=[r['rot_y']-r['orig_y'] for r in rows]
    return dict(n=len(rows),switched=sum(r['switches']>0 for r in rows),changes_y=sum(r['changed_y'] for r in rows),
                up=sum(i>0 for i in a),down=sum(i<0 for i in a),changes_Z=sum(r['changed_Z'] for r in rows),
                sums={k:{j:sum(r[k+'_'+j] for r in rows) for j in ('y','den','total','ordinary','Z')} for k in ('orig','rot','rule','early')})
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    loc=Path(sys.argv[2])
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:z=list(pool.map(trial,range(110592,111888),chunksize=6))
    write(z,loc/'display.csv')
    x={'all':describe(z),'same_accuracy':describe([r for r in z if r['same_accuracy']]),
       'same_accuracy_history':describe([r for r in z if r['same_accuracy'] and r['matched_history']])}
    (loc/'display_summary.json').write_text(json.dumps(x,indent=2)+'\n')
    print(x)
