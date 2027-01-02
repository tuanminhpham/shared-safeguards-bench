"""Post hoc. Order disputed work by the tentative decision. Resolve ties uniformly."""
from analyze import *
def main(path):
    with (path/'counts.csv').open() as f:
        r={(i['mode'],i['panel'],i['valid'],i['arm']):[int(i['n'+str(k)]) for k in range(4)] for i in csv.DictReader(f)}
    rows=[]
    for mode in ('plain','examples'):
        for arm in ARMS:
            a,b=[r[mode,PRIMARY,str(v),arm] for v in (0,1)]
            d={k:a[k]+b[k] for k in [1,2]}
            D=sum(d.values())
            for K in range(D+1):
                for policy in ['uniform','split_pass_first','split_hold_first']:
                    if policy=='uniform':
                        p={k:F(K,D) if D else F(0) for k in d}
                    else:
                        j=2 if policy=='split_pass_first' else 1
                        p={}
                        left=K
                        for k in [j,3-j]:
                            used=min(d[k],left)
                            p[k]=F(used,d[k]) if d[k] else F(0)
                            left-=used
                    assert sum(p[k]*d[k] for k in d)==K
                    wrong=a[3]+a[2]*(1-p[2])
                    good=b[3]+b[2]+b[1]*p[1]
                    rows.append(dict(mode=mode,arm=arm,policy=policy,slots=K,total_disputes=D,
                        review_prob_split_pass=str(p[2]),review_prob_split_hold=str(p[1]),
                        false_pass=str(wrong),valid_pass=str(good)))
    write(path/'queues.csv',rows)
    for mode in ['plain','examples']:
        with (path/(mode+'_slots.csv')).open() as f: ref=list(csv.DictReader(f))
        for row in rows:
            if row['policy']=='uniform' and row['mode']==mode:
                x=ref[row['slots']]
                assert x[row['arm']+'_invalid']==row['false_pass'] and x[row['arm']+'_valid']==row['valid_pass']
    print('Checked disputed-work scheduling against every uniform budget.')
if __name__=='__main__':
    main(Path(sys.argv[1]))
