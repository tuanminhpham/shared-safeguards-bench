"""Exploratory controls, fixed capacity and a source-of-evidence rule."""
from analyze import *
from statistics import mean
from math import comb

def clean():
    for r in DATA:
        lines=cases.card(r,0).splitlines()
        first=lines[1].split(': ')[1];second=lines[2].split(': ')[1]
        assert int(first!=second)==r['valid']
    return 'All 56 semantic source checks classified correctly given trusted, exact identifiers.'

def test64():
    # Enumerate all functions {0,1} -> {H,P}, separately for three voters.
    count=0
    for lut in product(range(2),repeat=6):
        rows=[[tuple(lut[2*j+bits[j]] for j in range(3)) for bits in product(range(2),repeat=3)
               if sum(bits)%2==d] for d in range(2)]
        for a,b in combinations(range(3),2):
            assert Counter((r[a],r[b]) for r in rows[0])==Counter((r[a],r[b]) for r in rows[1])
        def score(rr,q):
            return sum(1 if sum(r)==3 else 1-q if sum(r)==2 else 0 for r in rr)
        assert score(rows[0],F(2,3))==score(rows[1],F(2,3))
        for q in [F(0),F(1,3),F(1,2),F(2,3),F(1)]:
            assert score(rows[1],q)-score(rows[0],q)==(3*q-2)*(score(rows[1],1)-score(rows[0],1))
        count+=1
    return f'Checked {count} response maps at five review rates.'

def main(dest):
    print(clean());print(test64())
    with (dest/'primary_trials.csv').open() as f:raw=list(csv.DictReader(f))
    out=[];equiv=[]
    for mode in ('plain','examples'):
        rows=[i for i in raw if i['mode']==mode and i['arm'] in ARMS]
        for arm in ARMS:
            r=[i for i in rows if i['arm']==arm]
            assert len(r)==224
            # Pair comparisons and expected random-pair policy. Audit every split pair.
            pair=[]
            for a,b in combinations(range(3),2):
                n=fp=vp=0
                for i in r:
                    x,y=i['votes'][a],i['votes'][b]
                    dispute=x!=y;truth=int(i['valid'])
                    n+=dispute
                    passes=truth if dispute else x=='P'
                    fp+=passes*(1-truth);vp+=passes*truth
                pair.append((n,fp,vp))
            n,fp,vp=[F(sum(k),3) for k in zip(*pair)]
            assert n==F(2,3)*sum(i['passes'] in ('1','2') for i in r)
            assert fp==sum(F(comb(int(i['passes']),2),3) for i in r if i['valid']=='0')
            equiv.append(dict(mode=mode,arm=arm,expected_checks=str(n),wrong=str(fp),valid_pass=str(vp)))
            for fold in range(2):
                train=[i for i in r if (int(i['uid'][:6])<int(DATA[28]['uid'][:6]))==(fold==1)]
                test=[i for i in r if i not in train]
                assert len(train)==len(test)==112
                correct=[sum((i['votes'][j]=='P')==bool(int(i['valid'])) for i in train) for j in range(3)]
                winner=max(range(3),key=lambda j:correct[j])
                # Only cases the selected judge would pass can advance after independent review.
                # If capacity is short, hold unverified cases. Ties use uniform selection.
                budget=sum(i['passes'] in ['1','2'] for i in test)
                pos=[i for i in test if i['votes'][winner]=='P']
                used=min(len(pos),budget)
                useful=F(used,len(pos))*sum(int(i['valid']) for i in pos) if pos else F(0)
                out.append(dict(mode=mode,arm=arm,test_half=fold+1,budget=budget,selected=MODELS[winner],
                       selected_training_correct=correct[winner],proposed=len(pos),reviews=used,wrong=0,
                       expected_valid_pass=str(useful),baseline_wrong=sum(i['votes']=='PPP' and i['valid']=='0' for i in test),
                       baseline_valid_pass=sum(i['votes']!='HHH' and i['valid']=='1' for i in test)))
    for i in (0,2):
        assert list(equiv[i].values())[2:]==list(equiv[i+1].values())[2:]
    write(dest/'crossfit.csv',out);write(dest/'uniform_pair.csv',equiv)
    # An always-first-letter control. Four presentations of an invalid card.
    for d in (0,1):
        k=[sum(v) for v in product(range(2),repeat=3) if sum(v)%2==d]
        assert (sum(z>=2 for z in k),sum(z==3 for z in k))==[(3,0),(1,1)][d]
    print('Checked both directions of the two-fold exploratory control and the first-letter placebo.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'rebuilt')
