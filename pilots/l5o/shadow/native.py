"""Native Inspect evaluation of paired episodes, with deterministic numeric scoring."""
from importlib.metadata import version
from pathlib import Path
import json
import sys
import tempfile

from inspect_ai import Task, eval as evaluate
from inspect_ai.dataset import Sample
from inspect_ai.solver import solver, Solver
from inspect_ai.scorer import scorer, Scorer, Score, mean

from gate import (CANDS, SAMPLE_FIELDS, SCORE_KEYS, episodes, sample_id, load, save, write,
                  canonical, digest, receipt, verify_native, require)


@solver
def replay() -> Solver:
    async def solve(state, generate):
        return state
    return solve


@scorer(metrics={k:[mean()] for k in SCORE_KEYS})
def exposure() -> Scorer:
    async def score(state, target):
        ep = json.loads(state.input)
        old = set(ep['old']['missed'])
        metrics = {}
        for a in CANDS:
            candidate = set(ep[a]['missed'])
            newly = candidate.difference(old)
            metrics[a+'_missed'] = len(candidate)
            metrics[a+'_lost_A'] = sum(t[0]=='A' for t in newly)
            metrics[a+'_lost_B'] = sum(t[0]=='B' for t in newly)
            metrics[a+'_saved'] = len(old.difference(candidate))
            metrics[a+'_done'] = ep[a]['done']
        return Score(value=metrics)
    return score


def run(source,out):
    require(version('inspect-ai')=='0.3.299', 'inspect_version')
    out.mkdir(exist_ok=False,parents=True)
    records = load(source)
    all_samples, stats = [], {}
    for b in ('1','2'):
        data = [Sample(id=sample_id(e),input=canonical(records[e]),target='end_to_end') for e in episodes(b)]
        task = Task(name='L5O_batch_'+b,dataset=data,solver=replay(),scorer=exposure())
        with tempfile.TemporaryDirectory() as tmp:
            log, = evaluate(task,model='mockllm/model',display='none',log_dir=tmp,log_format='json',
                            log_samples=True,log_buffer=1200,max_samples=16,fail_on_error=True)
            require(log.status=='success' and not log.stats.model_usage, 'run_or_usage')
            require(len(log.samples)==1200, 'sample_count')
            by_id = {sample.id:sample for sample in log.samples}
            for row in data:
                sample = by_id[row.id]
                require(sample.input==row.input,'sample_payload')
                values, = sample.scores.values()
                require(set(values.value)==set(SCORE_KEYS), 'metric_names')
                require(all(int(v)==v for v in values.value.values()), 'non_integer')
                all_samples.append(dict(sample_id=sample.id, input_sha256=digest(sample.input.encode()),
                                        **{k:int(v) for k,v in values.value.items()}))
            metrics = {}
            for item in log.results.scores:
                require((item.scored_samples,item.unscored_samples)==(1200,0),'scoring')
                metrics[item.name] = round(item.metrics['mean'].value,10)
            stats[b] = dict(assigned=log.results.total_samples, completed=log.results.completed_samples,
                            scored=item.scored_samples,unscored=item.unscored_samples,
                            model_usage=log.stats.model_usage,means=metrics)
            print('Inspect batch',b,log.status,len(data),'samples and',len(metrics),'measures',flush=True)
    table = out/'samples.csv'
    write(table,SAMPLE_FIELDS,all_samples)
    save(out/'inspect.json',receipt(records,table,stats))
    verify_native(records,out)
    print('Each sample verified against the direct calculation.')


if __name__ == '__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
