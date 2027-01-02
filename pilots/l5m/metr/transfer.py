"""Post hoc comparison using outcome dispersion of the other aliases on the same task."""
from fractions import Fraction
from collections import defaultdict
import numpy as np


def transfer(version, data, grouped, base_seed, draws, rates):
    size = len(np.unique(data[:, 0]))
    # Compute exact fractions so that tied scores receive an unbiased random priority.
    aliases = range(size)
    stats = defaultdict(lambda: defaultdict(list))
    for alias, _, _, task, _, _, _, y in data:
        stats[int(task)][int(alias)].append(int(y))
    means = {t: {a: Fraction(sum(v), len(v)) for a, v in by_agent.items()}
             for t, by_agent in stats.items()}

    for target in aliases:
        subset = data[data[:, 0] == target]
        n = len(subset)
        dispersion = {}
        for task in set(subset[:, 3]):
            others = [rate for a, rate in means[task].items() if a != target]
            assert len(others) > 1
            p = sum(others) / len(others)
            dispersion[task] = min(p, 1-p)
        rank = {s:i for i,s in enumerate(sorted(set(dispersion.values())))}
        signal = np.array([rank[dispersion[t]] for t in subset[:, 3]])
        # Draw the same reserve and same random priority as the first two RNG calls in replay.py.
        rng = np.random.default_rng(base_seed + 10000*version + target)
        reserve_order = rng.random((draws, n)).argsort(axis=1)
        u = rng.random((draws, n))
        y = subset[:, -1]
        full = y.sum()
        for rate in rates:
            k = n*rate//100
            m = n-k
            donor = reserve_order[:, :k]
            pre = full - y[donor].sum(1)
            penalty = np.zeros_like(u)
            np.put_along_axis(penalty, donor, signal.max()+2, axis=1)
            for mode, shift in [('random',0), ('high',-signal), ('low',signal)]:
                removed = np.argpartition(u + shift + penalty, k-1, axis=1)[:, :k]
                assert not np.take_along_axis(penalty, removed, 1).any()
                post = full-y[removed].sum(1)
                if mode == 'random':
                    original = grouped[version, rate, 'swap_random'][target]
                    assert original[0] == target and np.array_equal(original[5], pre)
                    assert np.array_equal(original[6], post)
                yield (version, rate, 'dispersion_'+mode), (target, n, k, full, m, pre, post)
