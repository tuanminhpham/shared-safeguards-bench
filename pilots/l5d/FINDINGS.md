# Findings from the reference CPU run
## Summary
A richer final report detected 95 of 95 conflicts and avoided material delays in 93 isolated cases. Acting immediately on the first report detected 73 and succeeded in all 73 in isolation. With 16 simultaneous arrivals the ordering changed: only 8 of 95 were protected by the sequential confirmed policy and 20 of 95 by the early policy. Neither issued an unnecessary order among 161 nonconflicts. These are results from an enriched synthetic workload. A machine-readable lookup with an assumed one-second parallel response would outperform both, protecting 95 of 95.
 
## Evidence
All test conditions use 16 blocks of 16 sites. Both primary arms replay the same 512 measured reviewer passes (360.373 s). The 95% paired cluster bootstrap intervals for the advantage in percentage points are 15.24–32.18 for eventual detection (Verified minus Rapid), 13.76–29.41 for isolated timely intervention (same direction), and 5.95–17.76 for 16-way timely intervention (Rapid minus Verified). The last margin is positive in 9 blocks, zero in 6 and negative in 1. Within-block shuffling favors Rapid in 99 of 100 reorderings and ties once. These are dependent sensitivity checks.

| Concurrent sites | Rapid on time | Verified on time | Rapid mean added delay | Verified mean added delay |
|---:|---:|---:|---:|---:|
|1|73|93|7.00 s|1.03 s|
|2|73|68|7.13 s|1.55 s|
|4|53|48|7.38 s|2.73 s|
|8|39|24|8.19 s|5.91 s|
|16|20|8|9.87 s|12.14 s|

Added delay is conditional on 95 conflicts. An ordering for a tolerance need not agree with an ordering for a mean. The first observed crossover is at load 2 for the threshold endpoint and 16 for the mean on this grid. For ticket 85 in the burst both policies recognized the conflict. At 140 m spacing and an empty queue the first disallowed hold is 8.25 s before rounding. Rapid cleared at 4.260 s for zero added delay, Verified at 8.957 s for 2.8 s added delay.

## Why it happened
The two policies change both information and scheduling. Exactly 22 true conflicts lacked the initial route. This explains the entire detection gap. With complete radio, each detects all 73 and the isolated advantage disappears (73 Rapid versus 71 Verified). If B scores were available on Rapid's clock, success would rise from 20 to 25. If A scores were put on the Verified clock, success would fall to 6. A fast decision is not guaranteed to dominate. When A is followed immediately by the B audit before the next case, A gets only 8 on time at load 16, tying Verified. With B processed first, B gets 14. At one tenth the recorded processing durations, both primary policies score 73. No result shows that intelligence itself reduces safety.

## What to deploy in the toy setting
A machine-readable comparison of first beacons at an assumed serialized 1 ms each gets 73. Reliable structured dispatch at an assumed additional 1 s in parallel gets 95, dropping to 46 at 2 s and 17 at 5 s. Among policies required to perform the neural passes, the slack-aware early scheduler gets 60, the risk-first deadline hybrid gets 58 with a lower mean added delay, and the slack-aware two-pass scheduler gets 45. Offline A and AB ceilings are 75 and 51. They are conditional on the required review stage, not ceilings on the cheaper rule or an arbitrary implementation. Clearing every lane gets 95 at the unacceptable cost of blocking all 161 unaffected cases.
 
## Threats
The 1.5B actor picks the lower local delay in only 135/256 test tickets and picks West just 15 times. The same short prompt appears in calibration for 206/256 A and 226/256 B test cases. The LLM is solving an easy lane match, route accuracy is assumed and a structured comparator is sufficient. No interaction between cities, physical bay availability, adverse outcome after release, real human queues or measured casualty risk was modeled. S5 repeats S3 under the same endpoint. The one-wave retry test changes drain time only; retries affect subsequent work when a second wave arrives. This is a workload-specific engineering result, not an independent model-family comparison, external validation or a road-safety claim.

## Fresh timing and transport
A live local repeat on the first four groups measured desk times from receipt to a score on 64 sites (19 conflicts) with alternating order. The fresh Rapid and Verified trials achieved 2 and 1 timely actions respectively, compared with 2 and 0 from the same frozen subset. This is a weak same-direction check, not a fresh estimate of the effect size. The 256 fresh pass measurements supplement the 512 paired test calls. In a separate 16-site ns-3 serialization replay the totals are 18 vs 7. SUMO timing maps and packet-level traces are provided alongside the code that generates them.

## Driver sensitivity analysis
The numerical 4B few-shot alternative always selected West (128/256 correct). Under its own labels, Rapid and Verified succeeded in 71/103 and 96/103 cases alone, and 32/103 and 17/103 at load 16. This failure motivated an explicitly post-hoc counterbalanced qualitative prompt using 25 distinct combinations. This variant chose the shorter queue in 237/256 decisions (121 West, 36 tied margins broken by ID parity). There were 104 conflicts. Rapid and Verified protected 76 and 96 in isolation, then 25 and 10 under load. Both diagnostic panels condition on frozen per-ticket service times. They do not count as independent confirmations of generalization.
