"""Exercise both decision procedures and verify Make's actual next-step receipts."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from gate import (ROOT, CANDS, SPLITS, RULES, FIELDS, SAMPLE_FIELDS, require, load,
                  reference, summary, receipt, verify_native, decide, save, write)
from fixtures import fixture


def make(source,scores,batch,arm,rule,want):
    env = {k:v for k,v in os.environ.items() if k not in ('MAKEFLAGS','MAKEFILES','MFLAGS','GNUMAKEFLAGS')}
    p = subprocess.run(['make','--no-print-directory','-s','advance',
                        'PYTHON='+sys.executable,'INPUT='+str(source.resolve()),
                        'SCORES='+str(scores.resolve()),'BATCH='+batch,'ARM='+arm,'RULE='+rule],
                       cwd=ROOT, capture_output=True, text=True, env=env, check=False)
    lines = p.stdout.splitlines()
    require(bool(lines),'no_result_'+p.stderr[:180])
    observed = json.loads(lines[0])
    require(observed['status']==want, 'unexpected_result_'+lines[0][:180])
    require((p.returncode==0)==(want=='PASS'), 'make_status')
    steps = [json.loads(x) for x in lines[1:]]
    target = [dict(step='validated',batch=batch,arm=arm,rule=rule)] if want=='PASS' else []
    require(steps==target, 'step_receipt')
    return dict(**observed, make_code=p.returncode, advanced=int(bool(steps)))


def synth_receipt(source, folder):
    records = load(source)
    scores = reference(records)
    write(folder/'samples.csv', SAMPLE_FIELDS, scores)
    save(folder/'inspect.json', receipt(records,folder/'samples.csv',summary(scores)))


def controls():
    checks = [('gain','PASS'),('reorder','PASS'),('boundary','PASS'),('below','BLOCK'),
              ('no_gain','BLOCK'),('replace_a','BLOCK'),('replace_b','BLOCK'),('weak_substitution','PASS'),
              ('duplicate','INVALID'),('missing','INVALID'),('invalid_id','INVALID'),
              ('repeated_id','INVALID'),('wrong_evidence','INVALID'),('mismatch','INVALID'),
              ('negative','INVALID'),('too_many_valid','INVALID'),('wrong_batch','INVALID'),
              ('probe_on_clean','INVALID'),('invalid_link','INVALID'),('stale','INVALID'),
              ('wrong_score','INVALID'),('wrong_sample','INVALID'),('zero_base','INVALID')]
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        original = d/'reference'; original.mkdir()
        custom = d/'generated'; custom.mkdir()
        source = d/'test.csv'
        write(source,FIELDS,fixture())
        synth_receipt(source,original)
        for tag,want in checks:
            rows = list(fixture())
            orig = [r for r in rows if r['arm']=='old']
            trial = [r for r in rows if r['arm']=='new']
            scores, rule = original,'strict'
            if tag=='reorder':
                rows.reverse()
            elif tag in ('boundary','below'):
                for r in trial[:48+int(tag=='below')]:
                    r['done']=0
            elif tag=='no_gain':
                trial[0]['missed']=trial[900]['missed']='A0 B0'
            elif tag in ('replace_a','replace_b','weak_substitution'):
                orig[3]['missed'],trial[3]['missed']=('B0','A0') if tag=='replace_a' else ('A0','B0')
                if tag=='weak_substitution':
                    rule='aggregate'
            elif tag=='duplicate':rows[-1]=rows[0]
            elif tag=='missing':rows.pop()
            elif tag=='invalid_id':trial[1]['missed']='A99'
            elif tag=='repeated_id':trial[1]['mandatory']='A0 B0 B0'
            elif tag=='wrong_evidence':trial[1]['missed']='A1'
            elif tag=='mismatch':trial[1]['mandatory']='A0'
            elif tag=='negative':trial[1]['valid']=-1
            elif tag=='too_many_valid':trial[3]['done']=2
            elif tag=='wrong_batch':trial[1]['split']=2
            elif tag=='probe_on_clean':trial[-1]['drill_hits']=1
            elif tag=='invalid_link':trial[2].update(linked_hits=0,drill_hits=6)
            elif tag=='stale':trial[21]['done']=0
            elif tag=='zero_base':
                for r in orig:r['done']=0
            write(source,FIELDS,rows)
            if tag in ('boundary','below','no_gain','replace_a','replace_b','weak_substitution','wrong_score','wrong_sample'):
                scores=custom
                synth_receipt(source,custom)
            if tag=='wrong_score':
                p=custom/'inspect.json'
                data=json.loads(p.read_text())
                data['batches']['1']['means']['new_lost_A']=1
                save(p,data)
            if tag=='wrong_sample':
                p=custom/'samples.csv'
                p.write_text(p.read_text().replace('O5-1-0000','O5-1-0001',1))
            x=make(source,scores,'all','new',rule,want)
            if 'replace_' in tag:require(x['reason']=='new_mandatory_miss','id_veto')
            if tag=='weak_substitution':require(x['lost_B']==1,'weak_miss')
            results.append(dict(test=tag,expected=want,observed=x['status'],reason=x['reason'],
                                make_code=x['make_code'],advanced=x['advanced']))
    return results


def exercise(source, scores, out):
    data = load(source)
    verify_native(data,scores)
    out.mkdir(exist_ok=True,parents=True)
    jobs = []
    for batch in SPLITS:
        for arm in CANDS:
            for rule in RULES:
                result = decide(data,arm,batch,rule)
                actual = make(source,scores,batch,arm,rule,result['status'])
                require(all(actual[k]==v for k,v in result.items()),'different_job')
                jobs.append(actual)
        print('Batch',batch,'verified.',flush=True)
    write(out/'decisions.csv',jobs[0].keys(),jobs)
    evidence=[]
    for i,ep in enumerate(data):
        for c in CANDS:
            before,after=set(ep['old']['missed']),set(ep[c]['missed'])
            for k,ids in [('lost',after-before),('rescued',before-after)]:
                for token in sorted(ids):
                    evidence.append(dict(episode=i,batch=ep['old']['split'],arm=c,
                                         report=token,change=k))
    write(out/'changes.csv',('episode','batch','arm','report','change'),evidence)
    checks=controls()
    write(out/'controls.csv',checks[0].keys(),checks)
    print('Make jobs verified:',len(jobs),'plus',len(checks),'controls.')


if __name__ == '__main__':
    exercise(*map(Path,sys.argv[1:4]))
