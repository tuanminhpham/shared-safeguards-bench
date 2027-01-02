# L5N | Who loses protection when a monitor improves?

[Interactive report](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/) · [Follow an episode](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/#trace) · [Search 28 tables](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/#data) · [Reproduction guide](REPRODUCE.md) · [Download the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/L5N_Reproducible.zip)

This study includes six fresh local LLM scoring runs, a controlled paired study, real reads and harmless downstream computations, two time-based replays, a workflow-outcome diagnostic, and a native Inspect AI plus Make regression gate. No production system or participant was enrolled. To reproduce from the archive see [REPRODUCE.md](REPRODUCE.md) or run `bash replay.sh` with the specified environment. To rebuild the interactive reader run `python3 explorer.py L5N_Explorer.html` or open the [standalone explorer](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/L5N_Explorer.html).

## What changes for a second workflow?

In each episode workflow A submits six of 24 reports for review. Workflow B has one report and its own alert decision. A sees either the overall agreement score alone or the same score with the number of discrepancies in a repeat check. Both arms use the same six model checkpoints. A and B compete for the last review before an automated consumer can act. We record each report that loses protection as well as each one that gains it.

| Policy | Timely A stops | Invalid B reports used | Newly exposed B reports | Valid work on time | Local build |
| --- | ---: | ---: | ---: | ---: | --- |
| Original | 714 | 188 | — | 20,831 | Reference |
| New signal | 1,085 | 175 | 48 | 20,831 | Block |
| One A slot per wave | 839 | 87 | 0 | 20,831 | Pass |
| Serve B first | 1,045 | 87 | 0 | 20,831 | Pass |
| Hold late alerts | 1,085 | 87 | 0 | 20,008 | Block |

See the [full policy table](output/policies.csv), [paired intervals](output/intervals.csv), [read attempts](output/clock.csv), [clock exceptions](output/exceptions.csv) and [build decisions](ci/recorded/decisions.json). All five arms have 6,121 review units. The cost of obtaining the extra signal is outside that budget.

## Conclusions

The stronger claim that changing A makes B worse on average did not pass the primary test. With 900 matched episodes, A timely stops rose from 714 to 1,085. B accepted 188 invalid reports under the original monitor and 175 under the new one. Net difference −1.44 percentage points, paired 95% percentile interval −3.67 to +0.78 percentage points, exact two-sided McNemar p = 0.2503. Overall episodes with any unsafe use declined from 484 to 272. The same net improvement concealed losses on specific reports. 48 B episodes became unsafe and 61 recovered. A lost 29 timely stops and gained 400. No assertion of a universal reversal is supported.

A comparison across capacities produced a more conditional result. With 3 or 4 reviews possible before use, the new policy did worse for B. With 5 it tied. Both versions improve in absolute terms as the deadline increases. A separate exploratory real clock sweep reproduced this change of direction. It is the same case set. Six out of 7,200 primary timing observations differed from discrete predictions. In the two main arms the reader consumed 48 newly exposed invalid B reports that triggered 408 actual inert jobs. Recovered reports avoided 484 others. These are counts in the experiment only.

## What changes the decision

The gate blocked the unrestricted upgrade because 48 previously protected B episodes became unsafe. Static reserve and B-first passed. Holding all late flagged work missed the utility target. B-first still allows 87 bad B reports lacking alerts. It assumes at most one B and a two-service-time deadline, so in the idealized model it protects flagged B by construction. The schedule is not a general guarantee against multiple simultaneous demands. The gate does not veto each newly missed A error, so report A losses separately.

A conditional cap on A (borrow) added only two timely A hits over B-first on the main sample. The model's zero new B losses became two in the first physical run and 6 and 8 in the two external arrival replays at 300 seconds. The rule baseline ranking by repeat mismatches then low agreement caught more timely A errors than the six-model panel, also on external outcomes. Additional diagnostics show the rule combined with B-first is competitive. H3 does not establish a transferable advantage over simple alternatives.

## Study boundaries

- A is the report triage workflow. B has one potentially critical report per episode. The monitor has the same six local checkpoints in both A arms. Only the new arm sees a diagnostic repeat count. Its acquisition cost is unknown. Equal units refer to review work. The new arm is an information upgrade, not a controlled comparison of checkpoint generations.
- The catalogue has 110 distinct observable profiles, two semantically related renderings and two letter orders per model. Each of the six checkpoints scored all 440, for 2,640 actual prompt evaluations. The 900 matched episodes reuse these probabilities. Fitting and measurement do not involve the old L5N-0 rows. The prompt and score catalogue are not independent human judgments. The aggregate is a mean probability, not majority vote.
- The error probabilities and signal generator are in study/design.py. Independent adjudication is idealized. Conditional on the latent wave difficulty, reports are generated with specified probabilities. They are not observed safety incidents. Every wave has four A reports. Oracle knows the labels and is a bound for timely stops under the unit model. Posterior uses privileged knowledge of the simulation parameters. It is a marginal individual score, not a joint oracle.
- A_hits counts timely stops among adjudicated A errors. B_unsafe means actual use in the specified rule model, not lateness alone. Any_unsafe counts episodes with at least one A or B misuse. Valid work automatically proceeds under an open policy by definition. Closed keeps late flagged work pending. Quarantine also holds B without an alert. The alone controls describe a hypothetical isolated B. Peak and queue fields there describe nominal pre-isolation order. The shift arm offsets B by one wave, preserving A. EDF and B-first agree on this common-deadline tie rule.
- Both external tables are numerical projections of the same AgentLogs release under CC BY 4.0. Read the attribution, transformations and selection flow in [timing](timing/README.md) and [outcomes](outcomes/README.md). Historical success count maps to overall agreement, and recent failures map to repeat disagreements. These are proxies. The model was not prompted to predict workflow failure. Reports in each batch are known at selection. Overlapping histories and repositories prevent interpreting those rows as independent safety evidence.
- Archive checks cover the original local plan and later analysis specifications. Files are local checksums, not third-party timestamps. The extension follows inspection of the discrete results. The simulation code and the explanation of deadlines are provided to support falsification.

## Attribution and implementation

The panel loader and role markers adapt the author's [L5M local runner](https://github.com/tuanminhpham/shared-safeguards-bench/tree/516d291350a2230baa45c3e9e27532021929d504/pilots/l5m/panel). Model links and exact hashes are in panel/MODELS.tsv. No raw public task descriptions, weights or personal identifiers are required. The reproducibility checks compare numerical records in a trusted local package. They are not production security controls.
