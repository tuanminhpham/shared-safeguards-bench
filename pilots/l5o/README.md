# Pilot L5O | Are we testing the stop button at the wrong time?

[Interactive report](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/) · [Offline explorer](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/L5O_Explorer.html) · [Reproduction guide](REPRODUCE.md) · [Study archive](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/L5O_Reproducible.zip)

Laboratory experiment, 2 January 2027. Six independent model checkpoints from six different families scored 2,640 prompts locally. A separate process consumed inert tokens on a measured clock. The study asks whether testing a stop uniformly across a job and testing at its required intervention time reach the same conclusion.

## Start here

Read [REPRODUCE.md](REPRODUCE.md). On Linux with CPython 3.12, NumPy 2.3.5, GNU Make and standard shell tools, run `bash replay.sh` in this directory for an offline rebuild. The script checks the recorded logits, profiles, receipts, tables, transfer diagnostic and gate behavior. Open L5O_Explorer.html locally to follow an episode or compare decisions. The numerical tables and code use zero-based IDs. Weights are excluded. Instructions for downloading and independently rescoring exact checkpoint revisions, running a fresh clock and invoking the real Inspect framework are separate. Timing runs are stochastic.

## What changes when we test at the time a stop is required?

Two workflows share a review queue. A selects six of 24 reports using either the number of checks passed alone or the same information plus nine repeat checks. An independent rule identifies the wave in which B must stop. With a guaranteed B alert, each schedule was tested on the same 1,800 critical episodes. A second process performed an inert computation if the invalid report was still visible.

| Time of test | Original | New signal | Change in percentage points |
| --- | ---: | ---: | ---: |
| All six waves, equally weighted | 2,793 / 10,800 | 2,777 / 10,800 | −0.15 |
| Wave requiring a stop | 481 / 1,800 | 540 / 1,800 | +3.28 |

The difference between the two changes was +3.43 points. The [paired intervals](outputs/paired.csv) use the episode as the unit of analysis. Explore the [example trace](outputs/example.csv), [policy results](outputs/policies.csv), [local build decisions](shadow/recorded/decisions.csv) and [public data projection](transfer/results/decisions.csv).

## Interpretation

- **O1.** A checker independently labels the sole B0 mismatch among six waves in each of 1,800 critical episodes. There are 600 clean episodes and a separate engineering set of 120. Repair of the single bad B0 record changes the core permission in all 1,800 cases by construction.
- **O2.** In the confirmed-alert probe, a uniform drill changes from 25.86% to 25.71% invalid use. At mandatory demand, invalid use rises from 26.72% to 30.00%. The paired difference of changes is +3.43 percentage points (95% interval +0.78 to +6.10). It misses the locked 5-point action criterion. Neither the laboratory threshold reversal nor the downstream joint success criteria were met. The primary wording, chosen panel and all unfavorable controls are retained. The model panel did worse at catching A defects when given repeat evidence.
- **O3.** The 72,000 timed test trials, 3,600 development trials and 96 controls have separate raw records. The probe endpoint is a downstream use receipt, not a prediction from queue length. Test counts are repeated observations within 2,400 episodes.
- **O4.** At four B arrivals prioritizing B cuts total misses from 3,640 to 3,160 while newly exposing 380 previously protected IDs. Selective hold cuts misses to 1,280 but retains only 67.03% of valid work. The complete hold lets no valid work through by the deadline in that condition. Equal offered review counts do not equate total costs.
- **O5.** Both logical lab batches give aggregate PASS and per-ID BLOCK for B priority and for the deterministic B-first rule in Inspect and Make. A second local workflow using projected public METR outcomes also shows aggregate improvement with new losses under a simple rule. Timing effects do not consistently transfer. No outside owner, permission, production log, live operation or adoption is represented. [HANDOFF.md](HANDOFF.md) is an unfilled protocol for an authorized future study.

## Evidence map

| Component | Inputs, methods and outputs |
| --- | --- |
| Commitments | PLAN.md, MEASUREMENT.md, SUPPLEMENT.md and stage-specific digests. Local commitments only. |
| Local panel | panel/PANEL.md, MODELS.tsv inside panel, panel/records and outputs/compute.csv. The runner builds on [L5N](https://github.com/tuanminhpham/shared-safeguards-bench/tree/869844ecb9d6313fd95170440979947db94fa3a9/pilots/l5n). |
| Generation and measurements | study, clock, outputs/test_inputs.jsonl.gz, outputs/test_roster.csv and outputs/test_exceptions.csv |
| Primary claims | outputs/paired.csv, by_batch.csv, decision.json and multi.csv within outputs |
| Secondary analyses | outputs/capacity.csv, variants.csv, example.csv, policies.csv and whole_parent.csv within outputs |
| Independent implementation checks | audit, shadow/recorded and transfer/results. See transfer/README.md for external source attribution, assumptions and exclusions. |

The unit of inference is a generated root. No result estimates the frequency of a catastrophic event. The primary effect tests the chosen workload and schedule. The public-data projection, a second wording and a separate queue give important limits on generality. No service is deployed by any script.
