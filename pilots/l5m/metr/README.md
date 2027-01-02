# L5M · Replay on public agent outcomes

**What can change if two reports have exactly the same number of scored trials?** This module uses actual published binary outcomes for AI agents. The membership changes are deliberately simulated. They provide no evidence of inappropriate omissions by METR, a real-world failure rate or a deployment decision. A higher agent success rate could even make a capability review stricter. Interpret upward and downward crossings as changes in an illustrative assessment.

## Run offline

From the `metr` directory use CPython 3.12 and NumPy 2.3.5. The scripts require no model, GPU, external service or raw task description. The two local plans have checksums and no independent timestamp. The second plan follows inspection of the duration-based contrasts.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c PROTOCOL.sha256 TRANSFER.sha256
out=$(mktemp -d)
python3 -B replay.py "$out"
diff -ru results "$out"
```

Expect 53 model-alias and release combinations, 1,749 first-draw identity checks and seven matching CSVs. Pinned versions help avoid minor numeric and ordering differences. The analysis reports arithmetic to eight decimal places. Do not treat printed precision as sampling precision.

## Check the original source

The [METR public analysis repository](https://github.com/METR/eval-analysis-public/tree/52cb829c7a2efb2d659285c4b1768d191d97f8d2) accompanies [Measuring AI Ability to Complete Long Tasks](https://arxiv.org/abs/2503.14499). We derived two anonymous numerical tables from [Time Horizon 1.1](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-1/data/raw/runs.jsonl) and [Time Horizon 1.0](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-0/data/raw/runs.jsonl). METR is the data source. This policy simulation, metric and interpretation are our own. No endorsement is implied. Consult the original publisher for reuse terms.

With curl and network access, the following optional commands obtain the two files at the specified commit, verify SHA-256, rebuild the numerical extracts in memory and compare uncompressed bytes. The second command independently replays the first three exchange policies at every rate from the original run IDs and durations with built-in Python sorting. It checks 180 and 297 contrasts respectively. To avoid downloads use an existing directory containing the source files, named runs_1.jsonl and runs_0.jsonl in that order.

```sh
raw=$(mktemp -d)
python3 -B extract.py "$raw"
python3 -B verify.py "$raw"
```

For each release the extract drops only rows with alias human. Version 1.1 has 24,008 source rows, including 773 human runs. The retained 23,235 trials cover 20 aliases and 228 tasks across 79 families. Version 1.0 has 41,629 rows, including 793 human runs. Its 40,836 model trials cover 33 aliases and 170 tasks across 50 families. The releases can share tasks, runs and models. Do not sum these numbers to estimate distinct trials.

Each identifier is coded by its index within the sorted distinct field values of the **entire pinned model-trial pool for that release**, before assigning any reserve. These codes cannot be recalculated on a replacement roster. Alias, run, task and family are separate codebooks. The version column uses sorted serialized task versions. Human time and token length are rank coded with ties preserved. Missing version or token information is -1. We keep only these fields and binary success, in original row order. No task prose, organization logs, model outputs or original run ID strings are included.

## What the analysis estimates

Compute the unweighted fraction of successful trials per model alias, then average those percentages equally across aliases in one release. Each row uses the publisher's score_binarized. METR fits its own duration and success relationship with task weighting. Our mean has no time units and should not be interpreted as a METR time-horizon result.

Use 200 paired draws per alias. The generator is NumPy default_rng with seed 511301 + 10000 × version suffix + zero-based alias index. Use the same underlying random priorities across rates. At each nominal rate r of 1%, 5% or 10%, compute k = floor(r × n) separately for a model pool of n. A nominal 10% of the pool corresponds to around 11% of the n−k baseline roster when backfilling.

- **Omit** k cases from all n. Rank by human completion time descending or ascending, or choose uniformly. Break ties uniformly using the same continuous random priorities.
- **Swap** k cases. Hold out an independent random reserve first to form the baseline n−k. Replace k cases from this baseline with all k reserve cases. Compare targeting the longest tasks, shortest tasks and random tasks. The selection rule cannot see target outcomes.
- **Within-task swap** preserves the exact multiset of task IDs and published task versions. Randomize runs within each alias, task and version. Form disjoint triples and sample k triples uniformly. Reserve the first member of each triple. Replace one of its two peers, selecting the longer or shorter run by token count, or a random peer. Missing token counts and ties use the random choice. Token counts are post-run signals. Missing versions grouped together do not establish true task equivalence. This comparison has a different reserve from the duration test.
- **Dispersion**, a post hoc transfer check, averages the task success proportions of all other available aliases after excluding the target. Rank tasks by how close that average is to one half. This tests routing based on mixed outcomes across other agents and attempts. It does not duplicate the L5L judge protocol. Exact fractions avoid ranking artifacts. Other aliases may be related to the target.
- **Unchanged and reorder** are valid controls under this order-insensitive mean. A stable run ID check assumes the submitted identity is bound to its original content. A matching set of regenerated positions verifies count only.

## Findings and boundaries

| Release and policy | Percentage points vs. matched random | Middle 95% of draw differences | Positive aliases |
|---|---:|---:|---:|
| 1.1, longest human time, 1% | +0.565 | +0.501 to +0.627 | 20/20 |
| 1.1, longest human time, 5% | +2.983 | +2.853 to +3.096 | 20/20 |
| 1.1, longest human time, 10% | +5.966 | +5.762 to +6.154 | 20/20 |
| 1.1, shortest human time, 10% | −3.520 | −3.705 to −3.338 | 0/20 |
| 1.1, longer repeat within task, 10% | +0.057 | −0.024 to +0.135 | 14/20 |
| 1.1, high dispersion, 10% | +1.820 | +1.610 to +2.011 | 12/20 |
| 1.0, longest human time, 10% | +6.405 | +6.257 to +6.559 | 33/33 |
| 1.0, longer repeat within task, 10% | +0.123 | +0.058 to +0.183 | 30/33 |
| 1.0, high dispersion, 10% | +1.134 | +0.981 to +1.279 | 18/33 |

At 10% on version 1.1, reserving 2,315 rows leaves 20,920 scored before and after each exchange. The original alias mean is 68.058%, the random exchange mean 68.060% and the longest-task exchange mean 74.026%. The large contrast is sensitive to case mix. The much smaller within-task contrast also changes the selection variable and sampling scheme, so it cannot establish how much of the main effect is caused by any one factor. Low-dispersion removal produces −1.559 points in 1.1 and +5.327 in 1.0. There is no universal direction.

At the illustrative threshold of 75% on version 1.1, targeted long-duration replacement gives 733 upward and zero downward crossings out of 4,000 alias-draw pairs. Random replacement gives 40 upward and 30 downward. These are dependent counterfactuals. A crossing need not mean the change is inappropriate if stakeholders explicitly redefine the test population.

Across the two releases, the identity audit covers the first draw per model, rate and policy. All 954 equal-size exchanges preserve positional IDs. All 477 within-task exchanges also preserve the task and version multiset. Comparing the frozen run IDs flags every exchange and all 477 omissions while accepting all 318 intact and reordered controls. This follows from constructing disjoint reserves and trusted unique IDs. The audit checks implementation correctness. Field detection performance remains unknown.

## Table map

- source.csv records counts, successes and missing metadata.
- summary.csv has 66 rows. The before and after columns give means over draws with equal model weight. change_pp subtracts the baseline. vs_random_pp subtracts the matched random result. draw_p025_pp and draw_p975_pp are percentiles across paired draws of the mean across aliases. They describe the simulation on this fixed corpus. They do not quantify population uncertainty. Positive and negative aliases use the mean contrast for each alias.
- alias.csv contains the same primary policies per alias. full_pct uses all n rows.
- thresholds.csv applies the fixed 50–90% grid in five-point steps to each realized score before averaging. The thresholds are illustrative.
- ledgers.csv records the first-draw checks with original and revised counts and raw successes. A value of one means the checked property agrees. The full original ledger is required to verify membership.
- dispersion_summary.csv and dispersion_alias.csv contain the additional transfer contrasts.
