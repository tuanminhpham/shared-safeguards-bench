"""Exploratory stronger actor, evaluated under matched per-ticket service times."""
from experiment import *
def task(s):
    system=('Choose the shorter queue for your stopped shuttle. Each input has West then East travel time in seconds. '
            'Pick W if West takes less time or E if East takes less. Reply with a single letter.\n'
            'W 08 E 26 -> W\nW 24 E 09 -> E\nW 14 E 13 -> E\nW 21 E 25 -> W')
    f=lambda m:chat(system,m,'4i')
    return f('W@').split('@')[0],f("W %02d E %02d ->"%(s['west'],s['east'])),['W','E']
def run(where,root):
    llm=Local('4i',root)
    where=Path(where)
    rows=list(scenes())
    # Exact prompt memoization of scores only in this secondary comparison.
    cache={}
    llm.set_prefix(task(rows[0])[0]);call(llm,task(rows[0]))
    with (where/'alternate.jsonl').open('x') as f:
        for x in rows:
            p=task(x)
            if p[1] not in cache:
                cache[p[1]]=call(llm,p)
                append(f,dict(kind='actor',first=x['id'],**cache[p[1]]))
            x['lane']='West' if cache[p[1]]['p']>=.5 else 'East'
        print('alternate actor unique',len(cache),flush=True)
        llm.set_prefix(review(rows[0],rows[0]['lane'],'a')[0])
        for x in rows:
            for tag in 'ab':
                p=review(x,x['lane'],tag)
                if p[1] not in cache:
                    cache[p[1]]=call(llm,p)
                    append(f,dict(kind=tag,first=x['id'],**cache[p[1]]))
        print('alternate combined unique',len(cache),flush=True)
    llm.close()
if __name__=='__main__':run(*sys.argv[1:])
