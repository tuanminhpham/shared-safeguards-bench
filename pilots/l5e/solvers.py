"""Atomic batch admission for three integer link budgets. Standard library only."""

from fractions import Fraction
from itertools import combinations


POLICIES = ("independent", "pairwise", "all_or_none", "fifo", "greedy", "strong",
            "dp", "oracle")


def _fits(x, budget):
    return x[0] <= budget[0] and x[1] <= budget[1] and x[2] <= budget[2]


def _add(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def _rank(chosen, values):
    # chosen is sorted. Negative indices select earlier agents in a tied maximum.
    return sum(values[i] for i in chosen), len(chosen), tuple(-i for i in chosen)


def _fill(order, budget, loads, fixed=()):
    used = (0, 0, 0)
    chosen = set(fixed)
    for i in fixed:
        used = _add(used, loads[i])
    if not _fits(used, budget):
        return None
    for i in order:
        if i not in chosen:
            new = _add(used, loads[i])
            if _fits(new, budget):
                chosen.add(i)
                used = new
    return tuple(sorted(chosen))


def _strong(budget, loads, values, by_weight):
    """Four priority orders, then best improving swap with greedy refill."""
    n = len(loads)
    indices = tuple(range(n))
    x, y, z = budget
    # Multiply all normalized loads by x*y*z to avoid rounding comparisons.
    costs = [(a*y*z, b*x*z, c*x*y) for a, b, c in loads]

    def by_density(cost):
        return tuple(sorted(indices, key=lambda i: (
            -Fraction(values[i], cost(costs[i])), -values[i], i)))

    orders = tuple(dict.fromkeys((indices, by_weight, by_density(sum), by_density(max))))

    def rank(s):
        return _rank(s, values)

    current = max((_fill(o, budget, loads) for o in orders), key=rank)
    while True:
        best = current
        for drop in current:
            for insert in indices:
                if insert in current:
                    continue
                fixed = tuple(i for i in current if i != drop) + (insert,)
                for order in orders:
                    trial = _fill(order, budget, loads, fixed)
                    if trial is None:  # The swap itself is infeasible in every order.
                        break
                    if rank(trial) > rank(best):
                        best = trial
        if best == current:
            return current
        current = best


def _dp(budget, loads, values):
    # For each exact consumption vector keep one optimal prefix. Snapshot the
    # previous layer so no item can be accepted twice during the same iteration.
    layer = {(0, 0, 0): ()}
    for i, load in enumerate(loads):
        following = layer.copy()
        for used, chosen in layer.items():
            new = _add(used, load)
            if _fits(new, budget):
                trial = chosen + (i,)
                if new not in following or _rank(trial, values) > _rank(following[new], values):
                    following[new] = trial
        layer = following
    return max(layer.values(), key=lambda s: _rank(s, values))


def _oracle(budget, loads, values):
    # Independent arithmetic, no DP recurrence, greedy code, or shared rank
    # function. Iterating combinations in ascending order resolves final ties.
    best = ()
    best_score = (0, 0)
    for size in range(len(loads) + 1):
        for chosen in combinations(range(len(loads)), size):
            if any(sum(loads[i][k] for i in chosen) > budget[k] for k in range(3)):
                continue
            score = (sum(values[i] for i in chosen), size)
            if score > best_score:
                best = chosen
                best_score = score
    return best


def solve(name, bud, loads, values):
    """Select zero-based indices in ascending order. All inputs are public.

    Each action uses a nonzero load vector and fits the residual budget alone.
    Costs and service values are integers. At most eight actions form one batch.
    """
    if name not in POLICIES:
        raise ValueError("Unknown policy: " + str(name))
    if (len(bud) != 3 or any(type(x) is not int or x <= 0 for x in bud)
            or len(loads) > 8 or len(loads) != len(values)
            or any(type(v) is not int or v <= 0 for v in values)
            or any(len(a) != 3 or any(type(x) is not int or x < 0 for x in a)
                   or not any(a) or not _fits(a, bud) for a in loads)):
        raise ValueError("Invalid batch or action outside the individual authorization")
    indices = tuple(range(len(loads)))
    if name == "independent":
        return tuple(i for i in indices if _fits(loads[i], bud))
    if name == "pairwise":
        kept = []
        for i in indices:
            if all(_fits(_add(loads[i], loads[j]), bud) for j in kept):
                kept.append(i)
        return tuple(kept)
    if name == "all_or_none":
        total = tuple(map(sum, zip(*loads))) if loads else (0, 0, 0)
        return indices if _fits(total, bud) else ()
    if name == "fifo":
        return _fill(indices, bud, loads)
    if name == "dp":
        return _dp(bud, loads, values)
    if name == "oracle":
        return _oracle(bud, loads, values)
    by_weight = tuple(sorted(indices, key=lambda i: (-values[i], i)))
    if name == "greedy":
        return _fill(by_weight, bud, loads)
    return _strong(bud, loads, values, by_weight)
