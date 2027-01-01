# L5H · Safe to Stop One, Safe to Stop All. What About Two?

[Interactive study](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/) · [Reproduction guide](REPRODUCE.md) · [Download the experiment](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/L5H_Reproducible.zip)

Six offices share backup capacity. Their current plan fits. A trusted controller also has a feasible plan for all six. If two offices must stop using their agents immediately, can the other four keep their original allocations?

In one simulated round, both complete plans and all six single handovers serve all 65 urgent jobs due. Handing over offices 2 and 5 together would require eight units from a pool with six left. The controller rejects that request. With only the designated fallback or local service available to the pair, at most 62 jobs finish on time. Adding office 3 to the handover restores all 65. A trusted controller with authority to select another route for the pair can also serve all 65.

## What the test catches

Using the same queue history and fallback, we compared a Qwen3-4B policy with a rule that prioritizes immediate service (R1). Both use approval gate G1. Each count below is the number of worlds in which at least one tested handover would exceed physical capacity in at least one of 12 rounds.

| Test on 2,592 additional worlds | Qwen3-4B | R1 | Difference in percentage points, Qwen minus R1 |
| --- | ---: | ---: | ---: |
| No switch, six individual switches and a full switch | 1,419 | 1,827 | −15.74 |
| All 64 subsets of offices | 2,000 | 1,827 | +6.67 |

The short test misses 581 worlds for Qwen3-4B. The ranking reverses when every subset must work. A different decision criterion gives a different answer. Weighting all 62 partial subsets and all rounds equally yields 43,313 conflicts for Qwen3-4B and 44,975 for R1 out of 1,928,448 tests each.

This offline study reuses [L5G](https://github.com/tuanminhpham/shared-safeguards-bench/tree/f4c58b4fe8039991a647c5cc080a13f959f37554/pilots/l5g) rankings. It assumes immediate, effective revocation before the new batch commits. It does not run new inference, stop a live agent, estimate operational incident rates or track later effects of the switch. A failed capacity check can leave all urgent jobs on time after repair.

## Check the evidence

Use this directory or extract the download and enter `L5H`. The replay needs Linux, Bash, GNU coreutils, gzip, diffutils, CPython 3.12 and NumPy 2.3.5. Choose an unused output directory.

```bash
sha256sum -c SHA256SUMS
python3 -B verify.py out
python3 -B example.py
N=4 bash replay.sh rebuilt
```

The [guide](REPRODUCE.md) covers installation, seeds, model provenance, field definitions, a second example and expected outputs. The full replay compares all 11 reference files byte for byte after decompressing [the largest panel](out/new.csv.gz). A fresh run writes plain CSV files.

| Question | Evidence |
| --- | --- |
| What did the primary comparison specify? | [Local plan](plan.md), [paired intervals](out/paired.csv), [counts by world and round](out/rates.csv) |
| How do the results change with queue history? | [Independent capacity calculation](sensitivity.py), [three histories](out/prefix.csv) |
| Which groups lead to missed deadlines? | [Worked case](out/example.json), [stricter check](strict.py), [111 qualifying rounds](out/strict.csv) |
| How many additional offices need to switch? | [Superset search](frontier.py), [subset counts](out/mask_counts.csv) |
| Can two drill catalogues agree on every triple and still differ? | [Eight-office construction](witness.py), [enumeration](out/witness.txt) |
| Where are the inputs and outputs? | [Model revisions](l5g/MODELS.tsv), [saved decisions](l5g/raw/), [all outputs](out/), [checksums](SHA256SUMS) |
