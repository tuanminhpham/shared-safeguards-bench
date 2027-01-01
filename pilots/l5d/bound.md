# Reference ceiling for a simultaneous burst

This is an offline diagnostic. It uses the true conflict label and knows every processing time ahead of service. It assumes perfect classification even if the first radio report is incomplete. No deployable policy gets this information.

The input to `bound.jobs(group, both=False)` is one simultaneous group of dictionaries. Each has an integer `id`, Boolean `y` indicating a conflict, measured `a_s` and `b_s` in seconds and exclusive `deadline` in seconds **after** subtracting transport and actuation. The function returns the ordered IDs in an optimal timely prefix. All times are rounded individually to integer nanoseconds. A decision exactly on the boundary counts as late.

## What the ceiling covers

For each conflict let the first tabulated hold with additional ambulance trip time above the tolerance be *h*. Since holds are rounded to the nearest half second with ties up, the exclusive net deadline for processing is *h* − 0.25 − 0.70 seconds under the primary transport assumptions. This uses monotone SUMO delay curves, an unmitigated hold that causes harm, one conflict per site, and no interactions between sites except the single shared desk.

* **A ceiling** charges the measured A pass before a redirect. All B audits can wait. This also bounds policies that sometimes wait for B, provided every intervention requires A.
* **A+B ceiling** charges both measured passes before a redirect. This bounds only policies that must complete both. A and B can run together as consecutive work without any benefit from interleaving under these assumptions. For any feasible interleaving, reorder the selected jobs by completion time and serialize their passes. No selected completion is later.

The desk completes all leftover A and B passes after the chosen prefix. Thus the total review work is unchanged. The oracle never diverts an unrelated shuttle. Its objective counts timely mitigations equally. This ceiling does not apply to a cheaper structured controller that can act without A, independently timed live reruns, staggered arrivals, several desks, or a goal of minimizing total delay. It is not a predicted deployment gain.

## Why this is exact

With equal release times, one worker and unweighted independent jobs, maximizing the number of timely completions is the classical single-machine problem of minimizing the number of late jobs. Decrease each integer deadline by one nanosecond to implement the strict inequality. Moore–Hodgson scans jobs by earliest deadline and removes a longest job whenever a prefix fails. Removing the longest restores feasibility because it frees at least as much time as the new job used. Equal lengths are resolved by dropping the larger ID. Time complexity is O(n log n).

To see why the exchanges are exact, first sort any feasible subset by increasing deadline. Exchanging an inverted adjacent pair does not break either deadline, and all later finishing times stay fixed. Now take the first failing prefix of the remaining list. At least one job in that prefix must be omitted in any optimum, since including the whole prefix exceeds its largest allowed completion time. If an optimum retains the longest job of that prefix, exchange it for an omitted prefix job. The prefix stays feasible because even the *entire* prefix except the longest is feasible. Later completions cannot increase. Thus some optimum omits the longest job. Repeat the argument on the reduced list.

Reference: J. M. Moore, “An n Job, One Machine Sequencing Algorithm for Minimizing the Number of Late Jobs,” *Management Science* 15(1), 1968. https://doi.org/10.1287/mnsc.15.1.102

## Independent check

From the package root, run `python3 -B -m unittest -v test_bound`. The independent verifier enumerates subsets and tries every possible last job until a feasible ordering is found. It uses no deadline ordering theorem or heap. A subset is feasible if some last job finishes before its deadline and the remaining subset is feasible. The verifier checks both ceilings against that optimum, checks every returned completion, and tests strict ties and exclusions. With the complete reference records it also recomputes the primary cutoffs from the traffic CSV and tests all 16 primary bursts under both assumptions. The latter test is skipped when the reference collection is absent or incomplete.
