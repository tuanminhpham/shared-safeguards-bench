"""Exploratory variation of timing geometry after the first reference replay."""
import csv,sys
from pathlib import Path
from random import Random
from scenarios import boards,ABC
from decision import amount
from service import served_counts,SLACKS,total
from transport import uplink_ms,ack_ms,geometries

def experiment(primary):
    data=boards()
    with open(primary) as f:
        results=list(csv.DictReader(f))
    assert [int(t['id']) for t in results]==list(range(len(data)))
    for seed in range(601800,601928):
        gen=Random(seed)
        sites=[]
        for b in data:
            delay=uplink_ms(max(gen.sample(range(16),3)))+2000+ack_ms()
            sites.append((delay,gen.sample(geometries(),3)))
        for margin in SLACKS:
            counts=dict(gated=0,whole=0,optimal=0)
            for (delay,geo),b,res in zip(sites,data,results):
                live=[served_counts(x,g,delay,margin*1000) for x,g in zip(b['counts'],geo)]
                for key in counts:
                    counts[key]+=amount(b,ABC)-total(live,res[key])
            yield dict(seed=seed,slack_s=margin,**counts,gain=counts['gated']-counts['whole'])

def run(dest):
    rows=list(experiment(dest/'primary.csv'))
    for filename,items in [('timing_sensitivity',rows),('sensitivity_summary',list(aggregate(rows)))]:
        with (dest/(filename+'.csv')).open('x',newline='') as fd:
            w=csv.DictWriter(fd,fieldnames=list(items[0]),lineterminator='\n')
            w.writeheader();w.writerows(items)
def aggregate(rows):
    for margin in SLACKS:
        g=sorted(r['gain'] for r in rows if r['slack_s']==margin)
        assert len(g)==128
        yield dict(slack_s=margin,better=sum(a>0 for a in g),tied=g.count(0),worse=sum(a<0 for a in g),
                   minimum=g[0],maximum=g[-1],avg=round(sum(g)/len(g),3))
if __name__=='__main__':run(Path(sys.argv[1]))
