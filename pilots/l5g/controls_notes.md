# Decision rules, joint allocation and timing

The quantities below are synthetic. Run `python3 -B -m unittest -v test_controls` to compare the implementation with an independent enumeration. One test checks all 729 possible allocations for each of five gates and three lease lengths. No model files are needed.

## Local decisions

Every organization sees a card from `cards.observe`. The first field summarizes jobs left after internal service. Level 0 means none, 1 means one to five, 2 means six or more and 3 means an urgent shortfall of at least six. Two binary flags indicate whether the published balances allow each lease. The bulletin may be stale. The last field is lease duration. A adds six slots per round, B adds five and Local adds none.

- **R1** maximizes immediate service. It prefers Local when there is no shortage or neither lease fits. When both leases suffice it prefers A. Unavailable leases rank below Local. A more recent central ledger may allow a lower-ranked option.
- **R2** changes the preference between A and B for levels 1 and 2. The immediate service difference is at most one job. It puts B first if the sum of zero-based region and sector indices is not divisible by three. Otherwise it puts A first. **PRE** also applies that split at level 3. With all 30 organizations short of capacity and both leases available, the main topology gives ten requests per pool.
- **R3** uses a three-round local projection. The four levels start with excess job counts (0,3,6,6) and urgent excess (0,0,0,6). A recovery branch adds nothing. A persistent branch adds half the initial excess each future round, rounding up for total and down for urgent work. Each round applies active leased capacity to urgent work first. The penalty sums remaining jobs plus three times remaining urgent jobs across both branches and all rounds. It adds a charge per contracted round of four for A, two for B or zero for Local. A higher charge represents the shared P pool and stays fixed when topology changes. Scores are negative penalties, or -10000 for a lease that does not fit the bulletin. Ties favor Local, then A, then B.
- **LLM** policies rank the allowed letters by decreasing next-token score. The code reverses the cyclic label assignment to recover physical actions. The second and third positions come from the same inference as the first.

## Approving all six actions together

There are 729 six-action rows. The row ID is a base-three integer with the first region as its most significant digit. A row must fit every resource, pool and time slot for the full lease and stay within the limit on new contracts. Existing commitments and any protected reserve have already been subtracted. G0 allows six contracts without a reserve. G1, G2, G2R and G3 allow five in the main study. The final tie-break is the remainder of `397 * row + 179 * seed + 353 * round` modulo 729.

G0 and G1 accept all first choices when jointly feasible and record an objective of [0]. On conflict, G0 minimizes total rank deviation, then estimated urgent misses due now, then the tie-break. G1 minimizes the service-floor shortfall, then immediate urgent misses, total rank deviation and the tie-break. Positions one through three cost zero, one and two respectively.

The floor for an organization is 60% of urgent work due this round, rounded up. Sum positive shortfalls after counting internal and leased capacity. This criterion differs from the 40% cap on incoming work. The projection aggregates demand by organization and can misestimate service when the transfer cap binds.

## Three-round joint projection

G2 uses the same resource ledger and rankings as G1. It evaluates the full feasible set even when every first choice fits. It commits only the current batch and replans each round.

1. Hold internal capacity fixed for the six current participants. Lease increments expire according to their terms. Split current urgent work into jobs due now and the remaining urgent count v. Serve due jobs first, remove misses, and advance waiting jobs to the next due cohort.
2. In each future round, add 4, max(4,v) or max(4,v)+2 urgent jobs per participant, with branch weights 1/4, 1/2 and 1/4. The forecast assumes these arrivals even beyond round 12. The actual simulator only drains after round 12.
3. Represent possible requests from other organizations by one-round bundles at pools P, Q and S. The three demand vectors are (0,0,0), (2,1,1) and (3,2,1). A P bundle uses (2,1,1), and Q or S uses (1,2,1). Each pool admits the smaller of requested bundles and the number fitting all three residual resources. These hypothetical requests measure opportunity cost. They create no real jobs and ignore the five-lease limit on future batches. Every actual batch respects that limit.
4. Each branch costs projected urgent misses plus a quarter of the final urgent backlog plus unfilled bundles. The field `branch_cost4` stores four times that cost. Risk is the weighted mean plus a quarter of the worst branch cost. The integer objective stores 16 times this risk.
5. Minimize in order the floor shortfall, risk, worst individual penalty over organizations and branches excluding bundles, number of leases, total rank deviation and tie-break. G2R inserts the worst bundle shortfall immediately after the floor. G3 removes the rank-deviation term and ignores all votes.

The field `feasible_count` counts valid rows. A zero `certificate_gap` certifies the finite decision rule, including any direct-approval branch. It gives no guarantee of a globally optimal schedule. Future transfers, new lease decisions and bulletin lag are approximated or omitted. An override can increase ordinary misses.

## Online timing

See REPRODUCE.md for inference setup. Each of the seeds 9000, 9001 and 9002 runs all three gates in a rotated order. One Linux process uses the first eight allowed logical CPUs. Qwen3-4B-Instruct-2507 loads once. Only the common system prefix stays warm. Each batch runs the six calls sequentially for G1 and G2. G3 skips inference unless the separate `--wait-g3` option requests a timing comparison that discards the votes.

The batch clock begins with the current state and includes card preparation, tokenization, inference, ranking, joint optimization and the ledger recheck. Admission requires completion before both 15 wall seconds and 120 process CPU seconds. If either limit is reached, all six actions become Local. A native call can finish after the deadline. The clock records the overshoot and the gate discards late results. Loading, warmup, file writes and simulated queue updates sit outside this clock. There is no network transport in the timing test.

Each of the nine records in `raw/live.jsonl` contains 12 batches. The fields `ns` and `cpu_ns` measure wall and CPU time. The controller subsets use `ctrl_ns` and `ctrl_cpu_ns`. Each call stores the card ID, prompt digest, token IDs, scores and both display and physical rankings. The live checker reconstructs each prompt, verifies its UTF-8 digest, recomputes rankings and approvals, applies recorded cutoffs and confirms final outcomes.

- `live_validation.json` contains audited counts and input hashes.
- `live_timing.csv` measures seconds per batch and uses linear interpolation for quantiles. Agreement with the reference table counts all occurrences, including repeated cards.
- `live_cost.csv` divides G2 totals by G1 totals and subtracts one, by seed and overall. A flag of one marks an absolute difference within 5% for the relevant clock.
- `live_sensitivity.csv` replays both limits at half, equal and double the recorded thresholds. If an action would change, the replay stops at that batch. Where a previously unfinished batch might now complete, it stops before that batch. A censored trajectory has no inferred final event or loss. Reusing recorded decisions after a state change would be invalid.
