"""Build a self-contained viewer using the audited counts. No network, tracking, or evaluation API."""
import csv,json,sys
from pathlib import Path
def build(src,dest):
    groups={}
    for row in csv.DictReader((src/'counts.csv').open(encoding='utf8')):
        mode,models,arm,c=[row[k] for k in ('mode','panel','arm','valid')]
        if arm=='HP':continue
        groups.setdefault(mode+'|'+models,{})[arm+c]=[int(row['n'+str(i)]) for i in range(4)]
    for g in groups.values():
        for k in '01':
            a,b=g['even'+k],g['odd'+k]
            assert sum(a)==sum(b)==112 and sum(a[1:3])==sum(b[1:3])
    counts={}
    for row in csv.DictReader((src/'certificate.csv').open(encoding='utf8')):
        if row['valid']=='0':
            counts[row['mode']+'|'+row['panel']]=[int(row[k]) for k in 'n a b c ab ac bc'.split()]
    assert set(groups)==set(counts)
    text=Path(__file__).with_name('viewer.html.in').read_text(encoding='utf8')
    text=text.replace('/*PAIRS*/',json.dumps(counts,separators=(',',':')))
    dest.write_text(text.replace('/*COUNTS*/',json.dumps(groups,separators=(',',':'))),encoding='utf8')
if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
