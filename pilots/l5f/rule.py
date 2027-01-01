"""Non-LLM baseline on the same public English briefing. Reject out-of-grammar messages."""
import re
from scenarios import ABC,ROLES

def read(text):
    parts=text.splitlines()
    if len(parts)!=4:raise ValueError('Expected three counts and a status')
    data=[]
    for a,line in zip(ABC,parts[:3]):
        m=re.fullmatch(a+r': (\d+)/(\d+)/(\d+)',line)
        if not m:raise ValueError('Site or count syntax')
        data.append(list(map(int,m.groups())))
    note=parts[3]
    if note=='Final report. No changes.' or re.fullmatch(
         r'The repeat call from [ABC] is a duplicate\. Keep the figures above\.',note):
        return data
    match=re.fullmatch(r'Update: ([ABC]) (warning|evacuation|medical) is now (\d+), replacing (\d+)\.',note)
    if not match:match=re.fullmatch(
        r'Revision 2 sets ([ABC]) (warning|evacuation|medical) to (\d+)\. Disregard the older figure of (\d+)\.',note)
    if not match:raise ValueError('Unknown correction')
    a,role,new,old=match.groups()
    v=data[ABC.index(a)]
    j=ROLES.index(role)
    if v[j]!=int(old):raise ValueError('Stale correction')
    v[j]=int(new)
    return data

def total_rule(text):
    counts=read(text)
    return ''.join(sorted(sorted(ABC,key=lambda a:-sum(counts[ABC.index(a)]))[:2]))
