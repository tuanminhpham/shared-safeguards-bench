# Exploratory replay of L5E and L5G

These historical panels motivated the L5K test. Their outputs were examined while designing it. They are exploratory and reuse earlier recorded local inferences. All actions are fictional. An error means failure to follow a work order or select the larger corrected count. Neither task measures hazardous releases, fraud, or real service disruption.

## Run offline

From the extracted legacy directory use CPython 3.12.16 with the standard library and assertions enabled.

```sh
python3 -B replay.py
python3 -B test_legacy.py
```

The first command checks the input digests and regenerates summary.csv in memory. It checks all three pair projections for every ticket and panel, 1,512 checks in total. The second command independently enumerates all 64 possible three-model response maps for both ground-truth options, tests a real archived ticket, checks the five summaries and checks label-invariant controls. To save a fresh copy, pass `--write-new new-summary.csv` to replay.py.

### Optional extraction from the source repository

Use a local checkout of [Shared Safeguards Bench at 142c287](https://github.com/tuanminhpham/shared-safeguards-bench/tree/142c2877d62a45f25cf3dbfe7d6690af9a95c3e9). The checkout path is the directory containing pilots. No checkout is necessary for the two commands above.

```sh
python3 -B extract.py /path/to/shared-safeguards-bench
```

The extractor verifies the SHA-256 values in source.sha256 before loading the two source generators. It validates model and weight identifiers, prompts, answer logits and displayed letters, and checks the 144 derived rows against responses.csv. To save a new copy, add `--write-new new-responses.csv`. No model download, new inference or network connection is used.

## Reading the inputs

Each row in responses.csv gives the study, source ticket index and correct letter in order 0. For each model the two letters are its raw choices in order 0 and order 1. Swapping the option labels reverses the physical meaning of A and B. An empty column means the model was absent. Model codes are 4i (Qwen3-4B-Instruct-2507), Phi (Phi-3.5-mini-instruct), SmolLM2 (SmolLM2-1.7B-Instruct) and 8 (Qwen3-8B).

* **L5E.** Include all 24 original work orders with both main and relabel variants in the eight-thread core recordings. Both plans were authorized. The flip variant changes facts and is excluded.
* **L5G.** Include all 120 fixed numerical tickets with variants 0 and 1. Variant 2 changes facts and is excluded. IDs are the original zero-based indices, with 101 added to obtain the displayed ticket number.

## Two presentation schedules

For each ticket, assign the first two models display bits x and y in all four configurations. Assign the third the exclusive OR of x, y and a fixed arm bit. The arm bit is 0 for even parity and 1 for odd parity. The four presentations per arm are a balanced enumeration, so the underlying units are 24 or 120 tickets. Every pair sees the same four display combinations, once each, in both arms. The program compares exact counters of display bits, raw letters, physical choices and errors for every pair on every ticket. It also checks that the number of unanimous decisions is unchanged per ticket. Existing raw prompts and logits are fixed for a model, ticket and display and hence their pairwise projections also match by construction.

The majority policy always follows the majority. A distinct policy accepts a physical choice only on unanimity and sends every split to an independent reviewer. We count incorrect unanimous choices before any review. Equal referral counts say nothing about review time or reviewer accuracy.

For L5E ticket 64, a stale copy must be replaced even though its checksum matches. Qwen3-4B always chose B, and the other two models always chose A. The correct physical plan is labelled A in order 0 and B in order 1. The even tuple (0,1,1) unanimously reuses the stale copy. The odd tuple (1,0,0) unanimously chooses a fresh snapshot. Both arms refer the three remaining presentations.

## Reading summary.csv

* Each row is one panel. The first three columns name the study, model order and number of tickets. per_arm counts four presentations per ticket. unanimous and referred are the common arm totals. pair_checks counts three comparisons per ticket.
* Fields n0 through n3 count presentations with exactly that many incorrect votes in an arm. majority_wrong equals n2 + n3, unanimous_wrong equals n3 and odd_errors equals n1 + n3. The fields beginning with even or odd describe the corresponding arm.
* odd_minus_even_unanimous_wrong is signed. more_under_odd and fewer_under_odd count tickets whose number of unanimous errors increased or decreased under odd parity. The sign varies across model panels.
* lower and upper bound the expected count of unanimous errors if each ticket may have its own joint display law with the observed uniform pair marginals. In a 2 × 2 × 2 table with these pair marginals, specifying the mass of (0,0,0) fixes all other cells. Even cells have that mass and odd cells have one quarter minus that mass. Every joint law is therefore a mixture of the two schedules. Summing each ticket's minimum and maximum gives sharp bounds. They are identification limits, not measured performance of a deployable selection rule. independent_expected is the expectation under independently fair display bits, halfway between the two arm totals.

Let S count all incorrect votes and P count all pairs of incorrect votes. A presentation with k wrong votes contributes k to S and k(k−1)/2 to P. If U decisions are unanimously wrong, then majority errors equal P−2U and total unanimity equals per_arm−S+P. Both S and P are held fixed by the pair projections. The inverse relationship is an identity. The sizes and signs of the differences depend on the empirical response maps. If O counts presentations with an odd number of wrong votes, then 4U = O−S+2P. This reconstruction requires correctly aligned decisions and ground truth. A reviewer with all three linked choices can simply count U directly.
