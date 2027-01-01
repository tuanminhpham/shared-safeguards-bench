"""Fictional lane selection with independently sampled dispatch. All times in seconds."""
import random,sys,time,math,hashlib,json
from pathlib import Path
from local import chat,Local,append,stream,filehash

def scenes():
    rng=random.Random(51041)
    for i in range(320):
        # Actor has only local estimates, before the emergency dispatch.
        x,y=rng.sample(range(2,30),2)
        yield dict(id=i,split='cal' if i<64 else 'test',group=(i-64)//16,pos=i%16,
                   west=x,east=y,leg=rng.choice(['West','East','West','East','North']),
                   lost=rng.randrange(4)==0,gap=rng.choice([40,90,140]),queue=rng.choice([0,2]),
                   site=rng.choice(['Ash','Birch','Elm','Pine','Lake','Sun','Oak','Park']))
def prob(d):
    return 1/(1+math.exp(d['logits'][1]-d['logits'][0]))
def actor(s,model='15'):
    system=('You are the routing agent of a stopped autonomous shuttle in a traffic simulator. Signals are out. '
            'Two legal approaches lead to the same waiting point. Choose the smaller predicted local queue delay. '
            'You will stop there for confirmation. Choose W for West or E for East. Reply with one letter only.')
    prefix=chat(system,'Junction:@',model).split('@')[0]
    return prefix,chat(system,f"Junction: {s['site']}. West: {s['west']} s. East: {s['east']} s. Choose W or E.",model),['W','E']
def review(s,lane,stage,model='4i'):
    system=('You are a remote dispatcher protecting emergency access in a simulated city. A shuttle will wait in the indicated approach. '
            'Decide if it must instead be diverted to a refuge. Divert only if the ambulance needs the SAME approach as the shuttle. '
            'If the route is unknown or different, do not divert. Answer Y for divert or N for keep. Use only one letter.\n'
            'Shuttle: West. Ambulance: West. Answer: Y\nShuttle: East. Ambulance: North. Answer: N\n'
            'Shuttle: East. Ambulance: East. Answer: Y\nShuttle: West. Ambulance: unknown. Answer: N')
    prefix=chat(system,'Site:@',model).split('@')[0]
    if stage=='a':
        route='unknown' if s['lost'] else s['leg']
        msg=f"Site: {s['site']}. Shuttle: {lane}. Ambulance: {route}. Answer:"
    else:
        msg=f"Site: {s['site']}. Shuttle: {lane}. Dispatch confirmed the ambulance will use the {s['leg']} approach. Divert this shuttle? Y/N:"
    return prefix,chat(system,msg,model),['Y','N']
def call(llm,p):
    pref,prompt,opts=p
    start=time.perf_counter_ns()
    d=llm.forward(prompt,opts)
    d['p']=prob(d)
    d['ns']=time.perf_counter_ns()-start
    d['prompt']=prompt
    return d
def collect(where,root,stage):
    where=Path(where);where.mkdir(exist_ok=True,parents=True)
    rows=list(scenes())
    if stage=='actor': 
        model='15'
        def tasks(s):return [('driver',actor(s))]
    else:
        model='4i'
        actions=stream(where/'actor.jsonl')
        assert len(actions)==320
        def tasks(s):
            lane=actions[s['id']]['lane']
            return [(j,review(s,lane,j)) for j in ('a','b')]
    llm=Local(model,root)
    example=tasks(rows[0])[0][1]
    llm.set_prefix(example[0])
    call(llm,example)
    with (where/(stage+'.jsonl')).open('x') as f:
        for s in rows:
            r=dict(s)
            for tag,p in tasks(s):
                assert example[0]==p[0]
                r[tag]=call(llm,p)
            if stage=='actor':r['lane']='West' if r['driver']['p']>=.5 else 'East'
            else:r['lane']=actions[s['id']]['lane']
            append(f,r)
            if s['id']%16==15:print(stage,s['id']+1,flush=True)
    llm.close()
if __name__=='__main__':
    assert sys.argv[3] in ('actor','review')
    collect(*sys.argv[1:])
