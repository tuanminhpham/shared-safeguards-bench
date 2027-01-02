"""Drive real local Make subprocesses and retain normalized verdicts."""
from pathlib import Path
import csv
import json
import os
import subprocess
import sys
import tempfile

from gate import ROOT,N,ARMS,FIELDS,require,load,receipt,decide,save


def execute(source,scores,arm,expected):
    # These subprocesses always run the bundled fixed target on local trial files.
    env = {k:v for k,v in os.environ.items() if k not in ('MAKEFLAGS','MAKEFILES','MFLAGS','GNUMAKEFLAGS')}
    job = subprocess.run(['make','--no-print-directory','-s','accept','PYTHON='+sys.executable,
                          'INPUT='+str(source.resolve()), 'SCORES='+str(scores.resolve()), 'ARM='+arm],
                         cwd=ROOT, capture_output=True, text=True, env=env, check=False)
    lines = job.stdout.splitlines()
    require(bool(lines), 'no_gate_output_'+job.stderr[:200])
    gate = json.loads(lines[0])
    require(gate['status']==expected,'verdict_mismatch_'+str(gate))
    advanced = lines[1:]==['L5N_LOCAL_NEXT_STEP']
    require((advanced,job.returncode==0)==(expected=='PASS',expected=='PASS'),'pipeline_propagation')
    require(advanced or len(lines)==1,'unexpected_output')
    return dict(gate=gate, next_step=advanced, make_returncode=job.returncode)


def write_input(path, records):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def controls():
    fixture=[]
    for i in range(N):
        for arm in ARMS:
            fixture.append(dict(episode=i,arm=arm,A_hits=int(arm=='new' and i==0),A_total=1,
                              B_bad=1,B_flag=int(i!=1),B_unsafe=int(i==0),valid_done=1,
                              valid_total=1,fanout=(1,4,16)[i%3]))
    scenarios = [
        ('clean','PASS'),('reorder','PASS'),('throughput_98','PASS'),
        ('throughput_below','BLOCK'),('no_gain','BLOCK'),('offsetting_harm','BLOCK'),
        ('missing','INVALID'),('duplicate','INVALID'),('same_count_duplicate','INVALID'),
        ('mismatch','INVALID'),('invalid_outcome','INVALID'),('bad_number','INVALID'),
        ('stale_receipt','INVALID'),('tampered_score','INVALID'),('no_baseline','INVALID')]
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/'pair.csv'
        scores=Path(tmp)/'fixture.json'
        write_input(source,fixture)
        original=receipt(load(source))
        for tag,want in scenarios:
            rows=[r.copy() for r in fixture]
            new=[x for x in rows if x['arm']=='new']
            if tag=='reorder':
                rows.reverse()
            elif tag in ('throughput_98','throughput_below'):
                for r in new[:18+int(tag=='throughput_below')]:
                    r['valid_done']=0
            elif tag=='no_gain':
                new[0]['A_hits']=0
            elif tag=='offsetting_harm':
                new[0]['B_unsafe']=0
                new[1]['B_unsafe']=1
            elif tag=='missing':
                rows.pop()
            elif tag=='duplicate':
                rows.append(rows[0])
            elif tag=='same_count_duplicate':
                rows[-1]=rows[0]
            elif tag=='mismatch':
                new[0]['fanout']=4
            elif tag=='invalid_outcome':
                new[0]['B_unsafe']=2
            elif tag=='bad_number':
                new[0]['valid_done']='NaN'
            elif tag=='stale_receipt':
                new[1]['A_hits']=1
            elif tag=='no_baseline':
                for r in rows:
                    if r['arm']=='old':
                        r['valid_done']=0
            write_input(source,rows)
            synthetic_receipt=receipt(load(source)) if want=='BLOCK' or tag=='throughput_98' else original
            if tag=='tampered_score':
                synthetic_receipt=json.loads(json.dumps(original))
                synthetic_receipt['arms']['new']['means']['lost']=0.50
            save(scores,synthetic_receipt)
            observed=execute(source,scores,'new',want)
            verdict=observed['gate']
            if tag=='offsetting_harm':
                require(verdict['lost']==verdict['gained']==1,'pair_not_accounted')
                require(verdict['reasons']==['new_forbidden_acceptance'],'veto')
            if tag in ('tampered_score','stale_receipt'):
                require(verdict['reason']=='receipt_mismatch','mismatch')
            results[tag] = {k:v for k,v in observed.items() if k!='gate'} | {
                'status':verdict['status'],'detail':verdict.get('reason',verdict.get('reasons',[]))}
    return results


def exercise(source,scores,out):
    data=load(source)
    results={}
    for a in ARMS[1:]:
        expected=decide(data,a)
        observed=execute(source,scores,a,expected['status'])
        require(expected==observed['gate'],'direct_disagreement')
        results[a]=observed
        print(a,expected['status'],expected['reasons'])
    save(out/'decisions.json',results)
    tests=controls()
    save(out/'controls.json',tests)
    print(len(tests),'local control jobs matched.')


if __name__=='__main__':
    exercise(*map(Path,sys.argv[1:4]))
