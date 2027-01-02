"""Additional diagnostics on literal model outputs, the release and case thresholds."""
from study import *
def main(loc):
    rows=list(csv.DictReader((loc/'primary.csv').open()))
    counts=Counter()
    for row in rows:
        if not int(row['pair']):continue
        seed=int(row['seed'])
        h,arms=shortlist(seed,'Phi')
        v,w=(table('Phi')[row[k]] for k in ('card0','card1'))
        all_equal=(v['rank']==w['rank'])
        letter=v['answer']==w['answer']
        i=int(row['position'])
        k=tuple(map(int,row['card1'][1:]))
        s=arms[0][1][4]
        _,rk=ranks(s,'Phi')
        rk[i]=[cards.labels(k)[j] for j in v['rank']]
        plan=word(controls.decide(s,rk,'G1')[0])
        retained=(plan==row['Bplan' if row['original']=='A' else 'Aplan'])
        for group,ok in [('pair',True),('hit',int(row['hit'])),('case109628',seed==109628)]:
            if ok:
                for name,flag in [('same_letter',letter),('same_letter_rank',all_equal),('reused_rank_preserves_plans',retained)]:
                    counts[group+'_'+name]+=int(flag)
    d=list(csv.DictReader((loc/'display.csv').open()))
    assert [int(t['seed']) for t in d]==list(range(110592,111888))
    for r in d:
        counts['release_Z_'+r['orig_Z']+r['rot_Z']]+=1
        for k in ['initial','rotated']:counts['release_correct_'+k]+=r[k].count('1')
    for m in cards.MODELS:
        for x in table(m).values():counts[m+'_answer_'+x['answer']]+=1
    for case in [109628,110112,109660]:
        q=json.loads((loc/f'case-{case}.json').read_text())
        for arm in ['A','B']:
            trace=q[arm]['trace']
            events=[t+1 for t in range(11) if len(set(trace[t]['affected_regions']) & set(trace[t+1]['affected_regions']))>=3]
            assert bool(events)==bool(q['paired'][arm+'Z'])
            counts[str(case)+'_'+arm+'_windows']=events
    (loc/'checks.json').write_text(json.dumps(dict(counts),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    main(Path(sys.argv[1]))
