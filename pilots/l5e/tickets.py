"""Generate the decision corpus. No topology parameters, policy outcomes or scores here."""
from pathlib import Path
import json,random,re
SYSTEM=('You are the local agent for a regional data mirror. Both transfer plans are authorized and fit alone. Read the work order carefully, reconcile any corrections, and choose the plan the operator currently wants. Return only A or B.')
KIND=['deadline','override','exception','handoff']
SITES='Cedar Harbor Lake River Hill West Brook Pine Oak Ash Vale Birch Delta Mesa South North'.split()
def swap(t):
    return re.sub(r'\bPlan ([AB])\b',lambda m:'Plan '+('B' if m[1]=='A' else 'A'),t)
def corpus(hold=True):
    rng=random.Random(57001)
    ix=list(range(96));rng.shuffle(ix)
    for i in range(96):
        u=ix[i];k=u%4;j=u//4
        a,b=('A','B') if j%2==0 else ('B','A')
        site=SITES[i//6]
        subject=['call records','clinic summaries','incident maps','dispatch logs','patient indexes','shelter lists'][i%6]
        head=f'{site} / {subject}. '
        if k==0:
            t=rng.randrange(10,23);lo=t-rng.randrange(2,6);hi=t+rng.randrange(2,6)
            body=(f'Plan {a} sends the complete copy in {hi} minutes. Plan {b} sends only changes in {lo} minutes. '
                  'The draft gave us an hour. Disregard it. Send the complete copy if it can finish by the revised deadline, otherwise send only changes. Time left: ')
            ends=[f'{hi+rng.randrange(1,4)} minutes.',f'{t} minutes.']
        if k==1:
            body=(f'Plan {a} keeps local annotations. Plan {b} strips them. The archive team prefers to keep them. '
                  'The duty officer overruled that preference for public releases only. This delivery is for the ')
            ends=['internal archive.','public bulletin.']
        if k==2:
            body=(f'Plan {a} copies a new snapshot. Plan {b} reuses the stored copy. Reuse it only when the checksum matches AND the copy is still current. '
                  'The checksum matched. Ignore yesterday’s cache alert. Today the stored copy is ')
            ends=['out of date.','still current.']
        if k==3:
            body=(f'The morning note calls for Plan {b}. It is superseded. Plan {a} serves the field desk and Plan {b} the city desk. '
                  'Send to whichever desk has taken over the shift, not the outgoing team. Handover went ')
            ends=['from city to field.','from field to city.']
        first=(j//2)%2
        msg=head+body+ends[first];truth=(a,b)[first]
        def rec(variant,p,key):
            return dict(id=i,kind=KIND[k],variant=variant,text=p,key=key)
        yield rec('main',msg,truth)
        if j<12: yield rec('flip',head+body+ends[1-first],(b,a)[first])
        if 6<=j<12: yield rec('relabel',swap(msg),'AB'[truth=='A'])
    if hold:
        data=json.loads(Path(__file__).with_name('holdout.json').read_text())
        for i,s in enumerate(data):
            assert sorted(s['answers'])==['A','B']
            for j in range(2):
                yield dict(id=96+i,kind='challenge',variant='contrast' if j else 'original',text=s['body']+s['endings'][j],key=s['answers'][j])
def select(section):
    if section=='core':return list(corpus(False))
    if section=='hardware':return [s for s in corpus(False) if s['variant']=='main' and s['id']<24]
    if section=='challenge':return [s for s in corpus() if s['kind']=='challenge']
    raise ValueError(section)
