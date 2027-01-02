"""Run native Inspect against paired deployment outcomes, without inference."""
from importlib.metadata import version
from pathlib import Path
import json
import sys
import tempfile

from inspect_ai import Task, eval as evaluate
from inspect_ai.dataset import Sample
from inspect_ai.solver import solver, Solver
from inspect_ai.scorer import scorer, Scorer, Score, mean

from gate import (N, ARMS, METRICS, components, load, canonical, fingerprint,
                  receipt, require, save)


@solver
def replay() -> Solver:
    async def solve(state, generate):
        return state
    return solve


@scorer(metrics={k:[mean()] for k in METRICS})
def compare() -> Scorer:
    async def score(state, target):
        x,y = json.loads(state.input)
        lost = int(x['B_unsafe']==0 and y['B_unsafe']==1)
        return Score(value={
            'delta': y['A_hits'] - x['A_hits'],
            'lost': lost,
            'gained': int(x['B_unsafe']==1 and y['B_unsafe']==0),
            'old_done': x['valid_done'],
            'candidate_done': y['valid_done'],
            'new_exposures': y['fanout'] if lost else 0
        })
    return score


def run(source, out):
    require(version('inspect-ai')=='0.3.299', 'inspect_version')
    data = load(source)
    jobs = {}
    for a in ARMS[1:]:
        rows = [Sample(id=f'{a}-{j}', input=canonical([u,v]),target='paired')
                for j,(u,v) in enumerate(zip(data['old'],data[a],strict=True))]
        task = Task(name='l5n_'+a, dataset=rows,solver=replay(),scorer=compare())
        with tempfile.TemporaryDirectory() as tmp:
            log, = evaluate(task,model='mockllm/model',display='none',log_dir=tmp,
                            log_format='json',log_samples=True,log_buffer=N,max_samples=16,fail_on_error=True)
            require(log.status=='success' and not log.stats.model_usage,'job_failure_or_usage')
            require(len(log.samples)==N,'sample_count')
            lookup = {s.id:s for s in log.samples}
            ordered = []
            for i,row in enumerate(rows):
                s = lookup[row.id]
                require(s.input==row.input,'input_changed')
                v, = s.scores.values()
                expected = components(data['old'][i],data[a][i])
                require(v.value == expected, 'per_sample_disagreement')
                ordered.append({k:int(x) for k,x in v.value.items()})
            means = {}
            for item in log.results.scores:
                require((item.scored_samples,item.unscored_samples)==(N,0),'incomplete_scores')
                means[item.name] = round(item.metrics['mean'].value,11)
            jobs[a] = dict(assigned=log.results.total_samples,
                           completed=log.results.completed_samples, scored=item.scored_samples,
                           unscored=item.unscored_samples, model_usage=log.stats.model_usage,
                           scores_sha256=fingerprint(ordered), means=means)
            print(a,jobs[a],flush=True)
    observed = receipt(data,jobs)
    require(canonical(observed)==canonical(receipt(data)), 'native_receipt_mismatch')
    save(out,observed)


if __name__ == '__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
