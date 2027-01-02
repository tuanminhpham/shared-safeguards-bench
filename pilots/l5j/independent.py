"""Exhaustive independent check of the two-incident, unit-cost L5J model.

Run with Python 3. No dependencies or input files. A and B are mutually
exclusive incident identities, learned only after E slots. Each completed
review is valid in both futures. The common deadline is H slots after stop.
"""

LIMIT = 24


def enumerate_early(a, b, c):
    """Return optimal worst remaining work for every early budget.

    A policy can choose any one common prefix. Without feedback about
    identity, its relevant decisions are how many in each group it checks.
    Once identity is revealed, each late slot can remove one remaining
    required record. Taking off those slots preserves the ordering of plans.
    """
    best = [LIMIT + 1] * (LIMIT + 1)
    for x in range(a + 1):          # required only if A is recalled
        for y in range(b + 1):      # required only if B is recalled
            for z in range(c + 1):  # required under either recall
                left_a = a - x + c - z
                left_b = b - y + c - z
                used = x + y + z
                best[used] = min(best[used], max(left_a, left_b))
    for e in range(1, LIMIT + 1):  # include idle slots and checks of exempt records
        best[e] = min(best[e], best[e - 1])
    return best


def check():
    triples = budgets = cutoffs = 0
    for a in range(LIMIT + 1):
        for b in range(LIMIT + 1 - a):
            for c in range(LIMIT + 1 - a - b):
                triples += 1
                residual = enumerate_early(a, b, c)
                for h in range(LIMIT + 1):
                    passing = []
                    for e in range(h + 1):
                        budgets += 1
                        late = h - e
                        actual = max(0, residual[e] - late)
                        bound = max(0, c + max(a, b) - h,
                                    (a + b + c - e + 1) // 2 - late)
                        if actual != bound:
                            raise AssertionError((a, b, c, h, e, actual, bound))
                        if actual == 0:
                            passing.append(e)
                    if c + max(a, b) <= h:
                        cutoffs += 1
                        last = min(h, 2 * h - a - b - c)
                        if passing != list(range(last + 1)):
                            raise AssertionError((a, b, c, h, passing, last))
                    elif passing:
                        raise AssertionError((a, b, c, h, passing))
    print(f"Verified {triples:,} triples, {budgets:,} budget points, "
          f"{cutoffs:,} informed-feasible timing thresholds.")
    h, e = 14, 8
    for a, b, c, expected, cutoff in [(12, 12, 0, 2, 4), (8, 8, 4, 0, 8)]:
        residual = enumerate_early(a, b, c)
        misses = max(0, residual[e] - (h - e))
        latest = max(i for i in range(h + 1) if residual[i] <= h - i)
        if (misses, latest) != (expected, cutoff):
            raise AssertionError((a, b, c, misses, latest))
        print(f"a={a}, b={b}, c={c}, H={h}, E={e}: "
              f"minimax misses={misses}, latest safe E={latest}.")


if __name__ == "__main__":
    check()
