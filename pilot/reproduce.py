"""Regenerate and compare all archived deterministic summaries. No network."""
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
import sys, subprocess
from evaluate import run
from diagnostic import review
from compare_sync import report
from replay_local import experiment
from score import read
from local_models import predictions, fit, labels
BASE = Path(__file__).resolve().parent


def equal(a, b):
    assert a.read_bytes() == b.read_bytes(), (a, b)


def main():
    n = 0
    with TemporaryDirectory() as d:
        tmp = Path(d)
        run(BASE / 'runs', tmp / 'report')
        review(BASE, tmp / 'extra')
        (tmp / 'sync').mkdir()
        copyfile(BASE / 'sync/events.csv', tmp / 'sync/events.csv')
        report(tmp / 'sync')
        experiment(BASE, tmp / 'replay')
        subprocess.run([sys.executable, '-B', str(BASE / 'gate_test.py'), str(tmp / 'gate')], check=True)
        for k in ['report', 'extra', 'replay', 'sync', 'gate']:
            for f in sorted((tmp / k).glob('*.csv')):
                equal(f, BASE / k / f.name)
                n += 1
        for suffix, excluded in [('', set()), ('_excluding_H12', {k for k,
                v in labels.items() if v['pair_id'] == 'H12'})]:
            rows = predictions(fit(excluded), excluded)
            assert [{k: str(v) for k, v in r.items()} for r in rows] == read(BASE / f'predictions{suffix}.csv')
        print('Verified', n, 'CSV files including archived inputs and regenerated gate cases, plus both prediction tables.')
if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions. No -O.')
    main()
