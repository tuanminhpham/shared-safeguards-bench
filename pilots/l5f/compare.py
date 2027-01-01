"""Compare a new inference run to the archived one without copying measurements."""
from pathlib import Path
from csv import DictReader
import sys
def rows(path,name):
    with (Path(path)/(name+'.csv')).open() as f:return list(DictReader(f))
for table,key,field in [('upgrade_boards',('id','shift'),'omissions'),('calls',('id','role','model'),'answer'),
                        ('open_calls',('id','lang','role'),'choice'),
                        ('focused_calls',('id','model','shift'),'answer'),
                        ('primary',('id',),'proposed'),('primary',('id',),'whole')]:
    def index(path):
        return {tuple(r[x] for x in key):r[field] for r in rows(path,table)}
    a,b=map(index,sys.argv[1:])
    assert a.keys()==b.keys()
    print(table,field,'mismatches',sum(a[k]!=b[k] for k in a),'of',len(a))
for path in sys.argv[1:]:
    print(path,rows(path,'committee_comparison')[0])
    print(path,rows(path,'controller_timing'))
