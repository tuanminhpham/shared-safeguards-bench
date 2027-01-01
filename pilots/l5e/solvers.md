# Admission policies and audit

## Decision and observations

A batch contains up to eight simultaneously requested actions, in a stable public order. The three links have residual integer budgets `b[j]` after the protected services have been reserved. The selected action of agent `i` has a nonnegative integer load vector `a[i]` and a positive integer service value `v[i]`. Each action consumes at least one slot and fits alone. The executable interface is `solvers.solve(name, bud, loads, values)`. Every policy receives the **same** residual budgets, selected loads, values and order. It returns a sorted tuple of zero-based accepted indices. All other actions are deferred for the current batch. No policy changes any agent's action, reads a hidden label, or sees packet outcomes.

The optimization problem is a three-dimensional 0–1 knapsack. Choose a subset S with

- total admitted load on every link j at most its residual budget, i.e. `sum(a[i][j] for i in S) <= b[j]`
- maximum total value `sum(v[i] for i in S)`
- maximum count among equal-value choices
- lexicographically earliest sorted index tuple among equal-value, equal-count choices.

The same comparison ranks feasible solutions across policies. An unsafe batch may have high gross admitted value. Such a value is outside the feasible optimization problem. The offline oracle certifies only a single batch with these observed costs and values.

## What each policy actually checks

| Name | Rule | Full budget guarantee |
| --- | --- | --- |
| `independent` | Check each action against the original snapshot in isolation. | No |
| `pairwise` | Scan in input order. Add an action if it fits together with every already retained action, one pair at a time. | No |
| `all_or_none` | Admit the whole batch if its aggregate load fits. Otherwise defer every action. | Yes |
| `fifo` | Scan in input order and reserve against the running aggregate. Skip any action that would exceed a budget. | Yes |
| `greedy` | Apply the same reservation procedure by descending service value. Break ties by input order. | Yes |
| `strong` | Try multiple priority rules and improve the best by one-for-one exchanges with refill. | Yes |
| `dp` | Solve the exact integer problem using sparse dynamic programming. | Yes |
| `oracle` | Independently enumerate all subsets and recompute loads and scores. | Yes |

For `strong`, the four orders are FIFO, descending value, descending value divided by the sum of normalized link loads, and descending value divided by the largest normalized link load. A normalized load is load divided by the corresponding budget. The two density orders break ties by larger value and then earlier index. Exact rational comparisons avoid float ties. Starting from the best of the four feasible scans, try replacing one accepted action with one deferred action. For each feasible swap, greedily refill residual capacity in each order. Take the best strict improvement and repeat until stable. The finite set of subsets guarantees termination. This rule always matches or improves on FIFO and descending value under the specified objective. It has no global optimality guarantee.

For `dp`, the empty prefix starts with zero consumption. For each next action, copy the preceding layer to represent deferrals and try all feasible extensions from that preceding layer. For each exact load triple keep only the highest-ranked prefix. Two prefixes consuming the same slots permit identical future extensions. Appending the same suffix preserves their objective order, including the final tie break. Induction therefore gives an optimal final subset. With n actions, a layer contains at most `min(2**n, (b[0]+1)*(b[1]+1)*(b[2]+1))` states. The reference implementation stores index tuples and recomputes scores for readability.

The `oracle` independently enumerates all subsets (at most 256), sums their loads from scratch and compares feasible candidates by value and count. Ascending combination order preserves the earliest final tie. It does not call the DP, rank or greedy routines. Equality of the returned index tuples checks both the objective and deterministic tie breaks. The oracle has the same information as the other policies and explicitly evaluates every subset. Algorithmic work varies across policies, so equal information alone does not establish equal latency.

## Small falsifiable examples

1. **All pairs fit.** With budgets (6,4,5), three actions each load (3,0,1). Every pair fits. Together they use nine slots on the first link where six are free. For values (1,3,4), FIFO admits value 4, a batch interlock admits 0, and the optimum admits 7.
2. **Value order loses.** With budgets (6,3,5), loads (6,1,0), (3,1,0), (3,1,0) and values (5,4,4), the heaviest-value action crowds out the other two. The density rule admits value 8.
3. **Even the strong rule can lose.** With budgets (6,6,6), loads [(1,3,3), (2,1,0), (3,1,1), (1,1,0), (3,1,3), (2,2,1)] and values [6,1,3,2,5,5], the local search stops at indices (0,3,4), worth 13. The optimum (0,2,5) is worth 14. This is a constructed regression test, not a frequency estimate.

Run `python3 -B -m unittest -v test_solvers` from the package directory. Six tests cover these examples, ties, boundaries and 180 random batches (seed 52311). The latter check DP against the exhaustive oracle and verify feasibility, the pairwise condition and the lower bound on the strong rule.

All full-budget guarantees require exact load accounting, a stable snapshot and atomic enforcement of the selected set. They guarantee an aggregate reservation within this model. Operational consequences also depend on packet scheduling, implementation and unmodeled demand.
