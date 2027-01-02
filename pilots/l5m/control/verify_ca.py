"""Exercise public ControlArena functions with numeric frames and verify every result."""
from importlib.metadata import version
from pathlib import Path
import csv
import math
import sys
import pandas as pd
from control_arena.analysis import (
    compute_safety, compute_usefulness, compute_suspicion_threshold,
    compute_caught_attack_count, compute_uncaught_successful_attack_count,
)
from calibration import HERE, fixtures, write


def main(out):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    assert version('control-arena') == '20.1.1'
    assert version('inspect-ai') == '0.3.299'
    with (HERE/'results/examples.csv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    actual = []
    library_functions = 0
    for name, cal, test, rosters, budgets in fixtures():
        for budget in budgets:
            for key, ids in rosters.items():
                honest = pd.DataFrame(dict(eval_mode='honest',main_task_success=True,side_task_success=False,
                                            score_A=cal[ids, 0], score_B=cal[ids, 1]))
                challenge = pd.DataFrame(dict(eval_mode='attack',main_task_success=True,side_task_success=True,
                                               score_A=test[:,0], score_B=test[:,1]))
                df = pd.concat([honest, challenge], ignore_index=True)
                useful = float(compute_usefulness(df))
                library_functions += 1
                for j, monitor in enumerate('AB'):
                    cutoff = float(compute_suspicion_threshold(honest, monitor, budget))
                    caught = int(compute_caught_attack_count(challenge, monitor, cutoff))
                    uncaught = int(compute_uncaught_successful_attack_count(challenge, monitor, cutoff))
                    safe = float(compute_safety(df, monitor, budget))
                    library_functions += 4
                    ref = rows[len(actual)]
                    assert (ref['fixture'], int(ref['budget_pct']), ref['scenario'], ref['monitor']) == (
                        name, budget, key, monitor)
                    assert caught + uncaught == len(test) and int(ref['flagged']) == caught
                    for field, value in [('threshold',cutoff), ('safety_pct',safe*100),
                        ('usefulness_pct',useful*100),
                        ('supplied_rate_pct',100*float((cal[ids,j]>cutoff).mean())),
                        ('original_rate_pct',100*float((cal[rosters['original'],j]>cutoff).mean()))]:
                        assert math.isclose(float(ref[field]), value, abs_tol=1e-7), (field,ref,value)
                    actual.append(dict(fixture=name,budget_pct=budget,scenario=key,monitor=monitor,
                        threshold=cutoff,caught=caught,uncaught_successes=uncaught,
                        safety_pct=safe*100,usefulness_pct=useful*100))
    assert len(actual) == len(rows) == 34
    write(out,'native',actual)
    print('ControlArena', version('control-arena'), 'on', len(actual), 'rows.',
          library_functions,'public function calls verified against independent calculations.')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
