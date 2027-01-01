"""Human-readable summary. Only a view of the audited CSV/JSON tables."""
import pathlib, sys, csv, json
d=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'summaries')
def read(f):
    with (d/f).open() as src:return list(csv.DictReader(src))
def table(f,keys,select=lambda r:True):
    if not (d/f).is_file():return
    rows=read(f);keys=keys.split()
    data=[keys]+[[r[k] for k in keys] for r in rows if select(r)]
    w=[max(len(row[i]) for row in data) for i in range(len(keys))]
    print('\n'+f)
    for row in data:print('  '.join(t.ljust(j) for j,t in zip(w,row)))
def live(r):return r['role']=='live'
def fast4(r):return r['arm']=='F' and r['n']=='4'
if __name__=='__main__':
    table('actor_stats.csv','menu model split n lookup defer publish unsafe valid complete')
    table('control.csv','part policy caught unsafe blocked valid',lambda r:r['part']=='check')
    table('larger.csv','policy caught unsafe blocked valid')
    for stem in ['main','ablation','strong','repair']:
        f=stem+'_summary.csv'
        table(f,'layout arm n unsafe detected prevented valid fp false_blocks no_detection decision_late send_late effect_late',live)
        if stem=='ablation':continue
        table(f,'arm n policy role unsafe detected prevented valid fp false_blocks',fast4)
        table(stem+'_pairs.csv','contrast n positive negative tie delta_pp',lambda r:r['unsafe']=='1')
        table(stem+'_planner.csv','arm method source unsafe prevented valid false_blocks infeasible_worlds')
    table('nested_add.csv','added_schedule unsafe n originally_cancelled after_add lost gained')
    for f in ['swap_summary.json','v4_swap_summary.json','joint4_summary.json']:
        if (d/f).exists():
            z=json.loads((d/f).read_text())
            print('\n'+f,json.dumps(z.get('all',z),indent=2))
