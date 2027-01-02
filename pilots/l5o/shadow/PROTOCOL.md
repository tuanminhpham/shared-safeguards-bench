# L5O O5 shadow protocol

Local lock before access to the completed experiment or the shadow input. No external timestamp. This component assesses two consecutive batches in an isolated laboratory workflow. No external operator has provided a decision or an operating threshold. No real deployment, remote job, production pause or additional model call is part of this module.

## Assignment

Expect 2,400 distinct root episodes. Batch 1 has critical episodes 0–899 and clean episodes 1800–2099. Batch 2 has critical episodes 900–1799 and clean episodes 2100–2399. Require one row per episode and policy in old, new, first, selective, closed, rule and reserve. Pair each of the six candidates with old within episode. The 14,400 comparisons are correlated and do not supply additional independent observations. Inspect receives one sample per root, with the original and six candidate records together.

The input lists mandatory evidence and missed IDs. A miss is actual use under the supplied end-to-end rule, irrespective of any alert. Each ID is qualified by episode. Verify that missed IDs belong to the mandatory set. Identifiers A0 through A23 and B0 through B3 distinguish the workflows. Valid work is scored from all episodes, including clean cases. The old and new policies also carry results from separate timed probes in critical episodes only. In those episodes drill_hits is the sum of six failures and linked_hits indicates failure at the one designated wave. Other rows use zeros to encode unavailable probe data. Never use probe zeros for untested policies as evidence of safety.

## Decision rule

For each batch and for the full sample apply both rules independently. No threshold will be selected using observed data.

1. Count each missed mandatory report once per episode. Require a strict reduction in total misses relative to old.
2. Require at least 98% of baseline valid work completed by the deadline. Compare integer totals without rounding. A zero throughput baseline is invalid.
3. The strict rule also vetoes any newly missed mandatory report in A or B, irrespective of the number rescued. The weaker rule applies only steps 1 and 2.

An invalid input, partial pairing or inconsistent Inspect receipt must prevent the downstream step. Evaluate each candidate unchanged on both batches. Report a decision disagreement when a candidate would advance under the aggregate rule but the strict rule blocks it. A full-sample pass is descriptive and cannot override a failed batch. A gate decision here follows the supplied report-level outcomes. It is separate from the hypothesis tests on probe timing and policy effectiveness.

## Execution and negative checks

Run native Inspect AI 0.3.299 on both batches with a replay solver, no generation and per-sample logging. Retain normalized records with sample IDs, input digests, empirical scores and task summaries. Check every score and mean with a separate direct Python calculation. Use GNU Make to execute a local, inert verification target only after a successful gate. Check the actual target receipt and process exit status. Include positive and negative fixtures, the throughput boundary, an offsetting same-count substitution, malformed inputs, incorrect or stale scores, and absent or duplicated evidence.

These checks test reproducibility and decision propagation under trusted local data and software. They make no claim of operational deployment, independent endorsement, empirical demand timing or artifact authenticity.
