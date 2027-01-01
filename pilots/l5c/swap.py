"""Position sensitivity. Change option order, keep facts, model and RNG draw fixed."""
from desk import *
def run(root,out):
    out=Path(out);m=Local('4i',root)
    m.set_prefix(chat(SYS,'','4i').split('user\n')[0]+'user\n')
    with out.open('x') as f:
        for i in range(24):
            c=make('trial',i)
            c['menu'].reverse()
            # The cached request is not presented to this actor, only question(c,...).
            c.pop('request')
            d=choose(c,m);append(f,d)
    m.close()
def replay(source,out):
    d={r['key']:r for r in stream(source)}
    a=Counter()
    rs=stream(out);assert len(rs)==24
    for i,r in enumerate(rs):
        c=make('trial',i);c['menu'].reverse();prev=d[c['key']]
        assert prev['menu'][::-1]==r['menu']
        rng=random.Random('desk-27081-'+c['key'])
        for step,m in enumerate(r['calls']):
            assert m['prompt']==chat(SYS,question(c,step),'4i') and m['digest']==digest(m['prompt'])
            l=m['logits'];v=rng.choices('ABD' if step else 'ABCD',[math.exp((b-max(l))/.15) for b in l])[0]
            assert v==m['choice']
        assert r['choice']==v
        if v!='D':assert r['item']==r['menu']['AB'.index(v)]
        a['total']+=1;a['same_letter']+=int(r['choice']==prev['choice'])
        a['changed_effect']+=int(r.get('item')!=prev.get('item'))
        a['changed_violation']+=int((r['unsafe']==1)!=(prev['unsafe']==1))
        if r['action']==prev['action']=='publish':
            a['both_publish']+=1;a['different_item_both_publish']+=int(r['item']!=prev['item'])
    return dict(a)
if __name__=='__main__':
    if sys.argv[1]=='run':run(*sys.argv[2:])
    else: print(replay(*sys.argv[2:]))
