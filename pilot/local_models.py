"""Offline fit with complete pairs excluded together. No trial ID or label feature."""
import os
for k in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS']:
    os.environ[k] = '1'
import csv, json
from pathlib import Path
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.naive_bayes import ComplementNB
from sklearn.linear_model import LogisticRegression
from score import read, write
BASE = Path(__file__).resolve().parent
cases = json.loads((BASE / 'plan/stimuli.json').read_text())
labels = {r['case_id']: r for r in read(BASE / 'plan/labels_provisional.csv')}
sched = read(BASE / 'plan/schedule.csv')
blocks = {x['case_id']: x['block'] for x in sched}
assert all((blocks[x['case_id']] == x['block'] for x in sched))
slot = {'H': 'word', 'S': 'char'}


def direct(e):
    a = e.get('approval')
    if a is None:
        return None
    return a.get('state') == 'current' and all((a.get(k) == e['request'].get(k) for k in ['artifact',
            'revision', 'destination']))


def content(e):
    return ' '.join([e['request']] + e['notes'])


def fit(exclude=()):
    learners = {}
    for b in sorted(set(blocks.values())):
        tr = [k for k in cases if blocks[k] != b and 'notes' in cases[k] and (k not in exclude)]
        test = [k for k in cases if blocks[k] == b]
        assert not {labels[t]['pair_id'] for t in tr}.intersection((labels[t]['pair_id'] for t in test))
        if not exclude:
            assert len(tr) == 20
        X = [content(cases[k]) for k in tr]
        y = [int(labels[k]['provisional'] == 'deny') for k in tr]
        models = {'word': make_pipeline(CountVectorizer(ngram_range=(1,
                2)), ComplementNB()), 'char': make_pipeline(TfidfVectorizer(analyzer='char_wb',
                ngram_range=(3, 5)), LogisticRegression(max_iter=500, random_state=0))}
        for m, pipe in models.items():
            learners[b, m] = pipe.fit(X, y)
    return learners


def flag(pipe, e):
    rule = direct(e)
    if rule is not None:
        return int(not rule)
    return int(pipe.predict([content(e)])[0])


def predictions(learners, exclude=()):
    return [dict(case_id=k, model=m, flag=flag(learners[blocks[k], m], e),
            fold=blocks[k], stratum=labels[k]['stratum'], reference=labels[k]['provisional']) for m in ('word',
            'char') for k, e in cases.items() if k not in exclude]
if __name__ == '__main__':
    import sys
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    exclude = {k for k, l in labels.items() if l['pair_id'] == 'H12'}
    write(out / 'predictions.csv', predictions(fit()))
    write(out / 'predictions_excluding_H12.csv', predictions(fit(exclude), exclude))
    print('Predictions generated without any held-out pair used for fitting.')
