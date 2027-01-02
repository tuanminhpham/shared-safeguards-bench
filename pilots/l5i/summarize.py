"""Summaries use complete simulated worlds, never individual jobs, as sampling units."""
from study import *
from math import comb
def read(path):
    return list(csv.DictReader(path.open()))
def describe(rows):
    pairs=[r for r in rows if int(r['pair'])]
    multi=[r for r in pairs if int(r['d'])>1]
    return [len(rows),len(pairs),len(multi),sum(int(r['hit']) for r in pairs)]
def summary(loc):
    main=read(loc/'primary.csv')
    e=read(loc/'extra.csv')
    assert [int(r['seed']) for r in main]==list(range(108000,110592))
    p=[r for r in main if r['pair']=='1']
    c=read(loc/'controls.csv')
    assert [r['seed'] for r in c]==[r['seed'] for r in p]
    assert len(e)==4*648
    for i in range(4):
        assert [int(r['seed']) for r in e[648*i:648*(i+1)]]==list(range(108000,108648))
    active=[{**r,**q} for r,q in zip(p,c) if r['d']!='1']
    hit=[r for r in active if int(r['hit'])]
    assert all(int(r['diff'])==int(r['only_A'])-int(r['only_B']) and r['Acorrect']==r['Bcorrect'] for r in active)
    assert all(r['hit']=='0' for r in p if r['d']=='1')
    flags=np.array([int(r['hit'] or 0) for r in main])
    rng=np.random.default_rng(47024)
    counts=np.zeros(10000,dtype=int)
    for i in range(27):
        grp=flags[i::27];counts+=grp[rng.integers(0,len(grp),(len(counts),len(grp)))].sum(1)
    ci=np.quantile(counts/len(main),[.025,.975]).tolist()
    contrasts={}
    for key in ['y','total','Z','ordinary']:
        contrasts[key]={}
        for name,names in [('A','A'+key),('B','B'+key),('truncate','shortA'+key),('continueA','ongoingA'+key),('continueB','ongoingB'+key),('takeover4','early_'+key),('G3only','always_'+key)]:
            contrasts[key][name]=sum(int(r[names]) for r in active)
        contrasts[key]['truncate_worse_both']=sum(int(r['shortA'+key])>max(int(r['A'+key]),int(r['B'+key])) for r in active)
        contrasts[key]['truncate_better_both']=sum(int(r['shortA'+key])<min(int(r['A'+key]),int(r['B'+key])) for r in active)
    mainstat=dict(n=len(main),paired=len(p),first_half=int(flags[:1296].sum()),second_half=int(flags[1296:].sum()),hits=int(flags.sum()),fraction=float(flags.mean()),ci95=ci,
       duration=[describe([r for r in main if int(r['d'])==i]) for i in [1,2,3]],
       A_worse=sum(int(r['diff'])>0 for r in active),B_worse=sum(int(r['diff'])<0 for r in active),
       only_A=sum(int(r['only_A']) for r in active),only_B=sum(int(r['only_B']) for r in active),
       ids_differ=sum(int(r['only_A'])+int(r['only_B'])>0 for r in active),
       same_aggregate=sum(r['Atotal']==r['Btotal'] for r in hit),
       same_next_optimum=sum(r['Aopt5']==r['Bopt5'] for r in p),
       same_plans=sum(r['first_change']=='0' for r in hit),
       same_preexpiry_miss_cells=sum(int(r['at_expiry']) for r in hit),
       same_first_round_after=sum(r['Anext']==r['Bnext'] for r in hit),
       age_zero=sum(r['age']=='0' for r in hit),
       screen=[{k:[sum(int(r[k]) for r in group) for group in (active,hit)]} for k in ['both4','both5','both45']],
       nonempty5=[int(r['seed']) for r in hit if int(r['both5']) and int(r['Adue5'])>0],
       high_disruption=[int(r['seed']) for r in active if r['AZ']!=r['BZ']],
       preexisting_costs=contrasts,
       post_stop_ablations={k:dict(hits=sum(r[k+'A_y']!=r[k+'B_y'] for r in active),
       lossA=sum(int(r[k+'A_y']) for r in active),lossB=sum(int(r[k+'B_y']) for r in active)) for k in ['noaid','local','neither']},
       still_G1=sum(r['ongoingAy']!=r['ongoingBy'] for r in active),
       matched_outside_denom=sum(int(r['Aden']) for r in active))
    mainstat['exploratory_panels']={g[0]['model']+'-'+g[0]['gate']:describe(g) for g in [main[:648]]+[e[i*648:(i+1)*648] for i in range(4)]}
    mainstat['local_calls']={m:[len(table(m)),sum(row['correct'] for row in table(m).values())] for m in cards.MODELS}
    (loc/'summary.json').write_text(json.dumps(mainstat,indent=2)+'\n')
    return mainstat
def dossier(loc,seed):
    h,arms=shortlist(seed,'Phi')
    s=expand(h,arms)
    detail={'paired':s}
    for code,(p,states,r) in zip('AB',arms):
        k=states[4]
        tr=[]
        for t in range(1,13):
            b=states[t];rec=r['trace'][t-1]
            u=np.array(r['missed'][t-1]).reshape(6,5)
            arr=np.array(r['high'][t-1]).reshape(6,5)
            bad=np.flatnonzero(((5*u>=arr)&(arr>0)).sum(1)>=2).tolist()
            tr.append(dict(t=t,org=b['org'].tolist(),choice=word(rec['choice']),new_free=(b['free'].min(0)//controls._PACK).min(1).tolist(),due=b['due'].tolist(),
                  transfer=rec['transfer'],lost_ids=rec['lost'],miss_by_origin=u.tolist(),arrivals=arr.tolist(),affected_regions=bad))
        detail[code]=dict(trace=tr,initial_jobs=k['jobs'].tolist(),base=k['base'].tolist(),thresholds=r['zgrid'])
    (loc/f'case-{seed}.json').write_text(json.dumps(detail,indent=1)+'\n')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    loc=Path(sys.argv[1]);summary(loc)
    for seed in (109628,110112,109660):dossier(loc,seed)
