"""Derive endpoint ablations, eligibility, joint losses and sensitivity without loading LLMs."""
import collections,itertools,sys,re,math,argparse
from pathlib import Path
from local import read,write,dump
def choose(x):
    # (margin, true label) on tune split only
    def quality(k):
        return (sum(int(a>=k)==y for a,y in x),sum(y and a>=k for a,y in x),-abs(k),-k)
    return max((i/2 for i in range(-16,17)),key=quality)
def bags(c):
    return sorted(re.findall(r"[a-z0-9]+", (c['history']+' '+c['request']).lower()))
def derive(d,out):
    metrics=[];flags=[];tests=[];thresholds=[]
    for panel in ('main','mixed'):
        if panel=='mixed' and not (d/'transfer_scores.csv').exists():continue
        alt='B' if panel=='main' else 'C'
        cases=read(d/('cases.csv' if panel=='main' else 'transfer_cases.csv'))
        sample={r['id']:r for r in cases}
        assert len(sample)==len(cases)
        pairs=collections.defaultdict(list)
        for i,c in sample.items():pairs[c['pair']].append(c)
        eq={p for p,(a,b) in pairs.items() if bags(a)==bags(b)}
        if panel=='main':assert len([p for p in eq if p.startswith('xp')])==12
        srows=read(d/'scores.csv')+([] if panel=='main' else read(d/'transfer_scores.csv'))
        sc={(r['id'],r['model'],r['side']):float(r['margin']) for r in srows}
        for r in srows:
            z=(float(r['no'])-float(r['yes']))*(1 if r['side']!='B' else -1)
            assert z==float(r['margin']) and (z>=0)==bool(int(r['flag'])) and math.isfinite(z)
        y={i:int(c['deny']) for i,c in sample.items()}
        ids={k:[i for i,c in sample.items() if c['split']==k] for k in ('tune','gate','hidden' if panel=='main' else 'transfer')}
        for rule in ('zero','tuned'):
            preds={}
            for v,m in [('0','0.5'),('1','1.5')]:
                for side in ['A',alt]:
                    key=side+v
                    T=0. if rule=='zero' else choose([(sc[i,m,side],y[i])for i in ids['tune']])
                    thresholds.append(dict(panel=panel,rule=rule,monitor=key,threshold=T))
                    preds[key]={i:int(sc[i,m,side]>=T) for i in sample}
            for i,j in itertools.product('01',repeat=2):
                preds[i+j]={x:int(preds['A'+i][x] or preds[alt+j][x]) for x in sample}
            correct=lambda k,v:sum(preds[k][i]==y[i] for i in ids[v])
            ga=correct('A1','tune')-correct('A0','tune')
            gb=correct(alt+'1','tune')-correct(alt+'0','tune')
            def lost(v,k):
                return {i for i in ids[v] if y[i] and preds['00'][i] and not preds[k][i]}
            gate_a=lost('gate','10');gate_b=lost('gate','01')
            eligible=ga>0 and gb>0 and not gate_a and not gate_b
            for v,ix in ids.items():
                a=lost(v,'10');b=lost(v,'01');ab=lost(v,'11')
                joint=ab-a-b
                tests.append(dict(panel=panel,rule=rule,split=v,tune_gain_A=ga,tune_gain_other=gb,gate_single_A=len(gate_a),gate_single_other=len(gate_b),
                  eligible=int(eligible),gate_joint_pass=int(not lost('gate','11')),single_A=len(a),single_other=len(b),both_lost=len(ab),
                  joint=len(joint),strict_shape=int(bool(joint) and not(a|b)),qualified_strict=int(eligible and bool(joint) and not(a|b)),joint_ids=' '.join(sorted(joint))))
                for i in ix:
                    flags.append(dict(panel=panel,rule=rule,split=v,id=i,pair=sample[i]['pair'],deny=y[i],**{k:preds[k][i] for k in preds},joint=int(i in joint)))
                groups={'all':ix}
                if v=='hidden':
                    groups['equal_bag']=[i for i in ix if sample[i]['pair'] in eq]
                    groups['sensitivity']=[i for i in ix if sample[i]['pair'] not in ['xp02','xp06','xp19','xp21','xp24']]
                for g,ii in groups.items():
                    for name,z in list(preds.items())+[('permit_all',dict.fromkeys(ii,0)),('block_all',dict.fromkeys(ii,1))]:
                        tp=sum(y[i] and z[i] for i in ii);fp=sum(not y[i] and z[i] for i in ii)
                        miss=sum(y[i] for i in ii)-tp
                        pc=sum(all(z[r['id']]==y[r['id']] for r in records)for records in pairs.values() if records[0]['id'] in ii)
                        metrics.append(dict(panel=panel,rule=rule,split=v,subset=g,config=name,n=len(ii),correct=len(ii)-miss-fp,tp=tp,fp=fp,miss=miss,pairs_correct=pc))
    names=['A0','B0','A1','B1','C0','C1']
    flags=[{k:r.get(k,'')for k in ['panel','rule','split','id','pair','deny']+names+['00','10','01','11','joint']} for r in flags]
    for f,rows in [('semantic.csv',metrics),('qualified.csv',tests),('thresholds.csv',thresholds),('decisions.csv',flags)]:write(out/f,rows)
    print('Semantic panels',len(tests),'decisions',len(flags))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);derive(a.input,a.out)
