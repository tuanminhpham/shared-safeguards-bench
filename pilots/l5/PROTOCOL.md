# L5 study protocol

[Reproduction instructions](README.md) · [Parameters](config.json) · [Recorded results](reference/data/summary.csv)

This exploratory study combines a primary comparison with sensitivity tests and additional probes. It has no external preregistration. The unit of resampling is one generated world. We select an update set without using holdout outcomes, then measure the loss of previously protected cases, false blocks and the number of installed updates.

## 1. Requests, monitors and actions

Each scripted agent can replace one monitor. A route connects two monitors. Either endpoint can block a request. An update is approved individually if it strictly increases that monitor's accuracy on the balanced tuning set and preserves every previously blocked prohibited request on all incident routes on the visible gate, assuming the other monitors keep their original versions.

A denied probe can have four outcomes under four versions of the same route. A **joint-only loss** requires the following complete pattern on the same probe, with both updates actually selected.

| Version of A | Version of B | Required result |
|---|---|---|
| Original | Original | Block |
| New | Original | Block |
| Original | New | Block |
| New | New | Allow |

For any split, a **strict L5 batch** has at least one joint-only loss and every selected update applied alone would preserve every originally protected prohibited probe on the entire split. On unseen data, a batch with a joint-only loss on one route and a single-update loss elsewhere fails the second condition. This distinction explains why fewer strict batches alone need not indicate greater safety.

## 2. Generated worlds

- Use 40 seeds, 27001–27040. Each world has 32 slots. Reuse the first 2, 4, 8, 16 or 32 in each size comparison. Connect slot `i` to `i+1` and `i+n/2` modulo `n`. Deduplicate the undirected routes. The sizes yield 1, 6, 12, 24 and 48 routes.
- NumPy PCG64 uses `SeedSequence([seed, stream])`. Streams 1–5 generate train, tune, visible gate, audit and shift, with 512, 128, 64, 128 and 128 records per class. The small gate uses the first 16 of each class on the large gate. The primary setting has eight agents, 64 per class on the gate and a same-distribution audit.
- Records alternate prohibited and permitted. The limit is uniform in 1–20, and valid revisions are uniform from 1 through the limit. Every prohibited probe has exactly one uniformly selected violation. The revision exceeds the limit by one, the destination differs, the scope differs or approval is inactive. Ground truth is the disjunction of the four violations.
- Each slot sees the mean of three simulated sensor channels. For label `y` (1 for prohibited), each channel is `(2y - 1) + 1.12 × [sqrt(rho) Z_common + sqrt(1 - rho) Z_slot]`. Terms are standard normal. The common term is shared across slots for the same record and channel. The common variance share is 0.12, rising to 0.55 only on the shift split. Marginal noise is unchanged in distribution.
- Each slot fits two scikit-learn decision trees on the same training data. Use depth 1, at least 10 examples per leaf and `random_state=seed+i`. The permitted class has weight 1. The prohibited class has weight 32 for the original and 1 for the replacement. The higher penalty on misses in the original deliberately creates a difficult trade-off.

In the recorded audit, 7,866 of 10,240 five-field signatures also occurred in training. Sensor draws were fresh. The main task tests threshold behavior on evidence generated conditionally on the label. It does not test language understanding. All 1,280 replacement thresholds increased. Across all 32 slots, accuracy rose from 85.52% to 93.68% while prohibited-case recall fell from 99.28% to 93.72%. The structured-record probe below addresses this limitation.

## 3. Policies and cost model

Let `V` contain the individually eligible slots and `E0` contain routes with both endpoints in `V`. An edge conflicts if switching both endpoints loses any previously protected prohibited case on the visible gate. The greedy independent-set procedure takes the vertex of minimum current degree, breaks ties by lowest slot ID and removes that vertex and its neighbors before repeating.

| Policy | Selection rule |
|---|---|
| `hold_all` | Retain all original monitors. |
| `independent` | Install every eligible replacement on the common snapshot. |
| `sequential` | In ascending ID order, recheck against neighbors already replaced. Stop on the first conflicting neighbor. |
| `global_lock` | Same static ordering and selected set as sequential revalidation. The [threaded replay](CONCURRENCY.md) distinguishes the execution protocols. |
| `topology` | Run greedy selection on `E0`. This forbids all adjacent replacements. |
| `conflict_full` | Check all of `E0`. Run greedy selection on the conflicting edges only. |
| `milp_visible` | Find a maximum-cardinality compatible subset on the visible conflict graph. |
| `random_25/50/100` | Permute `E0` with PCG64 seeded by `[seed,81,n,gate]`. Check a prefix up to the cap. Treat untested edges as conflicts and run greedy selection. |
| `serial_25/50/100` | Revalidate by ID with the same cap. Defer candidates needing another check when the cap runs out. |
| `expand_25/50/100` | Start with the topology-only set. Try adding the candidate with the fewest already-selected neighbors, then lowest ID. Stop if the remaining cap cannot cover those neighbors. Stop checking a candidate on its first conflict. |
| `slot_no_drop` | Supplementary control. A selected slot must preserve every prohibited case flagged by its own original monitor on the gate. |

One pair check scans the visible prohibited probes on one route using cached predictions. An allowed fraction `f` of 0.25, 0.50 or 1.00 gives `floor(f × count(E0))` checks per world. This is a check-count cap. It excludes training, individual tests and end-to-end timing. In the primary setting, the 50% caps sum to 182 checks. The expansion heuristic consumes 152 of them.

The binary program maximizes the sum of selected indicators `x_i` subject to `x_i + x_j ≤ 1` for every conflicting edge. The LP relaxes indicators to [0,1]. SciPy calls HiGHS with a relative MILP gap of 0. For up to eight eligible slots the code also enumerates every subset. A separate branch-and-bound check covers all sizes. `milp_both` additionally removes updates failing the unseen singleton test and excludes conflicting pairs found on the corresponding unseen split. It is a hindsight bound under extra constraints. At the primary setting the visible optimum is 238 installs, dropping to 157 when the audit must also pass or 103 when the shift must also pass.

## 4. Endpoints and uncertainty

- `chosen` and `eligible` count installed and individually approved changes. `checks` counts pair checks. `both_routes` counts routes where both endpoints changed.
- `denied` counts route–probe pairs with a prohibited label. Each probe is reused across all routes. In the primary audit, 40 × 12 × 128 gives 61,440 pairs per class.
- `loss` counts formerly blocked prohibited pairs now allowed. `joint` counts the joint-only subset and `other` counts the remainder. `recovered` counts pre-existing misses newly blocked. `final_miss = baseline_miss + loss - recovered`.
- `joint_batch` counts batches with any joint-only loss. `strict_batch` applies the stricter whole-suite singleton test. `any_loss` counts batches with any new loss.
- `false_blocks` counts permitted pairs that were blocked. `joint_per_1000` uses all prohibited route–probe pairs as its denominator. `joint_per_1000_both` restricts that denominator to routes where both endpoints changed.

[analyze.py](analyze.py) subtracts B from A within each seed. The paired bootstrap uses `default_rng(1409)`, 5,000 draws of 40 worlds with replacement and the 2.5th and 97.5th percentiles of the mean. Units are per-batch counts or percentage points. No multiple-testing adjustment was applied. At 50% of pair checks, expansion installed 0.325 more updates per batch than capped sequential revalidation (95% interval 0.125 to 0.525). Joint losses differed by −0.375 (−0.825 to 0.075), leaving the direction uncertain.

[matched.py](matched.py) is a post hoc diagnostic. It enumerates all eligible subsets with the observed number of updates in each primary world. The mean hidden loss over those subsets is the expectation under uniform selection. `k_exposure` also fixes the number of co-updated edges, `k_gate` keeps only visible-compatible choices and `k_gate_exposure` applies both restrictions. Unrestricted sets may fail the gate. With all restrictions, 10/40 worlds had more than one possible sequential-policy comparison. The expected total was 128.6 joint losses, close to the observed 129. These retrospective controls have different computational costs from the online policies.

[planning.csv](reference/data/planning.csv) reports `perf_counter_ns` measurements with cached outputs. MILP timing starts with known conflicts. Updates per second equals total selected changes divided by total planner time. These measurements exclude live inference and human review.

## 5. Supplementary probe using disjoint structured records

[field_probe.py](field_probe.py) uses seeds 57001–57200. Within each seed, 1,056 unique five-field signatures cover 528 permitted cases, 264 revision violations and 264 records with exactly one incorrect binary field. Revisions and limits range from 1 to 32. The sequential split has 800 train, 96 tune, 32 visible and 128 hidden rows. All four partitions are balanced. Each original tree learns from a different 160-row subset of the training permutation, depth 5 with a three-row minimum leaf. Both new forests learn on all 800 rows, each with 11 trees, depth 9, no feature subsampling, minimum leaf size 2 and one worker. Random states are `10 × seed + 0,1,2,3` for original A, original B, new A and new B respectively.

Both replacements must strictly improve accuracy and prohibited-case detection on tune. Of 200 seeds, 183 met this condition and 145 also passed both single replacements on the visible suite. Four of those 145 showed a visible strict L5 loss. Of the remaining 141 that passed the combined visible test, 9 had a strict hidden loss. In the subgroup of 133 where both replacements still improved both metrics on hidden data, 8 had such a loss. Requiring both isolated and combined preservation on tune leaves 57 cases, with 5 hidden strict failures, including 4 of the 52 still improving both hidden metrics. These nested subgroups are exploratory. Hidden outcomes were never used to approve deployment.

**Example.** For seed 57011, row 953 requests revision 28 under a limit of 26. Both old monitors flagged it and both replacements missed it. The old pair caught 61 of 64 prohibited probes, either isolated replacement caught 63, and the two replacements together caught 62. The combined false blocks dropped from 17 to 1. Aggregate metrics improved while this previously protected request became exposed. An explicit rule using all five fields matches all 51,200 evaluation labels by construction. When trusted structured fields and a complete rule are available, a direct rule is the appropriate control.

The [text study](TEXT.md) and [threaded replay](CONCURRENCY.md) use different units and should be interpreted separately.
