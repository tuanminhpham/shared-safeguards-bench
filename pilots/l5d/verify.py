"""Reference-independent checker for the primary endpoint, using raw time sums."""
import csv,sys,json
from pathlib import Path
def load(p):
    return list(csv.DictReader(p.read_text().splitlines()))
def check(out,src=Path('raw')):
    events=load(out/'events.csv')
    cases={int(r['id']):r for r in map(json.loads,(src/'review.jsonl').read_text().splitlines()) if r['id']>=64}
    assert len(cases)==256
    meta=json.loads((out/'verdict.json').read_text())
    table={(int(r['gap_m']),int(r['queue']),int(float(r['hold_s'])*2)):float(r['delay_s']) for r in load(Path('traffic/delay.csv'))}
    capture=0
    for r in events:
        m=r['mode'];n=int(r['load']);i=int(r['id']);x=cases[i]
        if m not in ('Rapid','Verified'):continue
        k='a' if m=='Rapid' else 'b'
        cutoff=meta['threshold'][k]
        elapsed=sum(cases[h][stage]['ns'] for h in range(i-i%n,i+1) for stage in ('a' if k=='a' else 'ab'))
        chosen=x[k]['p']>=cutoff;match=x['leg']==x['lane']
        h=min(30000000000,elapsed+700000000) if chosen else 30000000000
        delay=table[x['gap'],x['queue'],(h+250000000)//500000000] if match else 0
        assert int(r['veto'])==chosen and int(r['y'])==match
        assert float(r['hold_s'])==h/1e9 and float(r['delay_s'])==delay
        assert int(r['timely'])==(match and delay<=2)
        assert int(r['late'])==(match and chosen and delay>2)
        assert int(r['false'])==(chosen and not match)
        capture+=1
    assert capture==2560
    pol=load(out/'policy.csv')
    for row in pol:
        assert int(row['timely'])+int(row['late'])==int(row['detected'])
        assert 0<=int(row['timely'])<=int(row['positive'])
        assert int(row['n'])==256
        if row['load'] in ['1','16'] or row['mode'] in ('Rapid','Verified'):
            ss=[q for q in events if q['load']==row['load'] and q['mode']==row['mode']]
            assert len(ss)==256==len({q['id'] for q in ss})
            for field in ['timely','detected','false','late']:
                assert sum(int(q[field]) for q in ss)==int(row[field])
    wide={q['mode']:int(q['timely']) for q in pol if q['load']=='16'}
    for r in load(out/'slack.csv'):
        assert int(r['timely'])<=wide['BoundA' if r['mode']=='Rapid' else 'BoundAB']
    print('Independent checks passed:',capture,'primary timing rows and',len(pol),'policy aggregates')
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else Path('raw'))
