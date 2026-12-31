"""Cross-check the browser model, the Python model and the saved chart data."""
import csv
import itertools
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bench


def snapshot():
    with (ROOT/'measure/recorded/summary.csv').open(encoding='utf8') as stream:
        rows = list(csv.DictReader(stream))
    with (ROOT/'measure/recorded/full.csv').open(encoding='utf8') as stream:
        trace = list(csv.DictReader(stream))
    detail = {}
    chart = {}
    for name in ['word_nb', 'char_lr', 'status_bit']:
        chart[name] = []
        for mode, width in itertools.product(['async', 'gate'], ['1','8']):
            matched = [r for r in rows if (r['mode'], r['width'], r['monitor']) == (mode,width,name)]
            assert len(matched) == 3
            def count(k):
                return sum(int(r[k]) for r in matched)
            p95 = statistics.median(float(r['valid_p95_ms']) for r in matched)
            chart[name].append([count('prevented'),count('late_stops'),count('misses'),
                                count('false_blocks'),p95,count('early')])
        late = [r for r in trace if r['monitor']==name and r['mode']=='async'
                and r['width']=='8' and r['prohibited']==r['flag']==r['committed']=='1']
        assert len(late)==chart[name][1][1]
        waits = [int(r['start_ns']) - int(r['verdict_ns']) for r in late]
        feasible = sum(int(r['effective_ns']) - wait < int(r['due_ns'])
                       for r, wait in zip(late, waits))
        first = late[0]
        relative = [round((int(first[k+'_ns'])-int(first['arrival_ns']))/1e6,3)
                    for k in ['verdict','start','effective','due']]
        detail[name]=dict(n=len(late), feasible=feasible,
                          median=round(statistics.median(waits)/1e6,3),
                          action=first['action'], rep=int(first['rep']), times=relative)
    return ('// Generated from recorded events and summaries by tests/parity.py\n'
            'const measured = ' + json.dumps(chart,indent=2) + ';\n'
            'const timing = ' + json.dumps(detail,indent=2) + ';\n')


def verify():
    params = [dict(zip(('burst','workers','protocol','service','deadline'),case))
              for case in itertools.product(bench.BURSTS,(1,2,3,8),bench.PROTOCOLS,
                                            (0,12,25,40),(5,30,50,100))]
    js = """
    const engine=require('./docs/engine.js');
    const params=JSON.parse(require('fs').readFileSync(0,'utf8'));
    for(const p of params)console.log(JSON.stringify(engine.simulate(p).rows));
    for(const two of [false,true])console.log(JSON.stringify(engine.ranking(two)));
    """
    result = subprocess.run(['node','-e',js],input=json.dumps(params),text=True,
                            cwd=ROOT,check=True,capture_output=True)
    lines=result.stdout.splitlines()
    assert len(lines)==len(params)+2
    for p,line in zip(params,lines):
        assert json.loads(line)==bench.simulate(**p),p
    for i,workers in enumerate((1,2)):
        js_ranks=json.loads(lines[len(params)+i])
        scores={tuple(s['service'] for s in r['values']):(r['A'], r['B'], r['gap']) for r in js_ranks}
        oracle={tuple(map(int,r['service_ms'].split('|'))):
                (r['blocked_a'],r['blocked_b'],r['gap_pp']) for r in bench.ranking(workers)}
        assert oracle==scores
    print(f'All {len(params)} simulations and 12 rank assignments match.')


if __name__=='__main__':
    path=ROOT/'docs/measurements.js'
    if sys.argv[1:]==['--refresh']:
        path.write_text(snapshot(),encoding='utf8')
    assert path.read_text(encoding='utf8')==snapshot()
    print('All 12 measured chart rows match the CSV.')
    verify()
