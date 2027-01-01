"""Post-hoc actor diagnostic: binned congestion, both orders, fixed service durations."""
from experiment import *
from desk import calibrate,aggregate
from ingest import verify
def task(left,right):
    sysm=('There is a power failure. Your shuttle must stop on one of two legal approaches. '
        'Your job is to minimize queue delay. Prefer a less congested road. '
        'Traffic increases from empty to light to moderate to heavy to gridlocked. '
        'Reply A for the first approach or B for the second. Output just A or B.')
    f=lambda txt:chat(sysm,txt,'4i')
    return f('Route:@').split('@')[0],f(f'Route: A has {left} traffic. B has {right} traffic. Choose A or B.'),['A','B']
def category(x):return ['empty','light','moderate','heavy','gridlocked'][min(4,(x-2)//6)]
def known(root):
    cache={}
    for x in stream(root/'review.jsonl'):
        for j in 'ab':cache.setdefault(x[j]['prompt'],x[j])
    for r in stream(root/'alternate.jsonl'):
        if r['kind'] in ('a','b'):cache.setdefault(r['prompt'],r)
    return cache
def mapping(d,forward):
    rows=list(scenes())
    for s in rows:
        west,east=category(s['west']),category(s['east'])
        p=forward(task(west,east));q=forward(task(east,west))
        def margin(d):return d['logits'][0]-d['logits'][1]
        s['tied']=margin(p)==margin(q)
        s['lane']='West' if (s['id']%2==0 if s['tied'] else margin(p)>margin(q)) else 'East'
    return rows
def run(root,weights):
    cache=known(root);m=Local('4i',weights)
    m.set_prefix(task('empty','light')[0]);call(m,task('empty','light'))
    with (root/'ordinal.jsonl').open('x') as f:
        def forward(p):
            if p[1] not in cache:
                cache[p[1]]=call(m,p);append(f,cache[p[1]])
            return cache[p[1]]
        rs=mapping(root,forward)
        m.set_prefix(review(rs[0],rs[0]['lane'],'a')[0])
        for x in rs:
            for j in 'ab':forward(review(x,x['lane'],j))
    m.close()
def replay(root,data):
    cache=known(root)
    logs=stream(root/'ordinal.jsonl');added={}
    for z in logs:
        assert z['prompt'] not in cache
        cache[z['prompt']]=z;added[z['prompt']]=0
    def lookup(p):
        if p[1] in added:added[p[1]]+=1
        d=cache[p[1]];verify(d,p);return d
    new=mapping(root,lookup)
    for s,x in zip(new,data,strict=True):
        for j in 'ab':s[j]=dict(lookup(review(s,s['lane'],j)),ns=x[j]['ns'])
    assert all(added.values())
    return new
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
