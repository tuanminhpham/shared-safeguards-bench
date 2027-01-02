# L5O transfer diagnostic • local evaluation workflow on METR outcomes

This is a second workflow in the same lab. It exercises a real pass-or-hold interface between Python processes using published agent outcomes. The schedule, success criterion, provisional pass and mandatory intervention are experimental. There were no human operators, external notifications, real model releases or benchmark changes. The simulated deadline is two completed reviews in a wave. Do not interpret it as a timing measurement. Earlier L5M used these same releases for a different question.

## Run offline

Use Linux and CPython 3.12.16 with its standard library. From the transfer directory in the L5O package, run the following commands. The result location must be empty. All file operations in the trial use an isolated temporary directory. No additional inference or network access is needed.

```sh
sha256sum -c PLAN.sha256 SOFTWARE.sha256
out=$(mktemp -d)
python3 -B workflow.py ../outputs/profiles.csv "$out"
python3 -B check.py ../outputs/profiles.csv "$out"
diff -qr results "$out"
```

The first program exercises two unittest tests. One rejects malformed grids and batch rosters. The second runs an isolated consumer, checks actual receipts for both authoritative values, and regenerates five CSVs. The verifier uses separate sorting and queue code to reconstruct trial assignments, queue positions, both decisions and the overall U and H means directly from the numeric source and the six-model profile grid. It never imports the adapter module.

## Data and attribution

The numerical records come from METR's [public analysis repository](https://github.com/METR/eval-analysis-public/tree/52cb829c7a2efb2d659285c4b1768d191d97f8d2), which accompanies [Measuring AI Ability to Complete Long Tasks](https://arxiv.org/abs/2503.14499). The input files, source digests and optional conversion code are the L5M numerical extracts for [Time Horizon 1.1](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-1/data/raw/runs.jsonl) and [Time Horizon 1.0](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-0/data/raw/runs.jsonl). Consult the source for terms. The analysis here is our own, with no implied endorsement. The releases may overlap. Never sum their sample counts as independent observations.

The extract omits human trials and all task or agent text. Identifiers are anonymous integer ranks within each release. Success is METR's published score_binarized field. Duration and token ranks are unused here. To verify the source conversion separately, supply a directory containing the two original files named runs_1.jsonl and runs_0.jsonl to `python3 -B extract.py PATH`. This optional helper downloads absent files with curl. The offline commands above do not call it.

## Experimental population

Use even alias codes as reference only. Odd codes supply the target reports. Omit unknown versions and targets with fewer than nine references on their exact task and version. The metadata counts were inspected when deciding eligibility. The comparison was locked locally before scoring the targets. Reference records and target records are distinct within a release. There is no chronological split. Sharing task families and repeatedly using references can create dependence. No new model was trained.

Sort each odd alias by family, task, version and run. Group 30 consecutive records into six waves. Each wave has four A records and a fifth, disjoint B record. No tail is transferred to another alias. The actual B outcome is excluded from ranking A. Keeping similar tasks together may couple B failures to A difficulty by construction. Do not infer that these tasks actually arrived at the same time.

A uses two proxy fields. The first is the success decile across references shifted into the 90–99 grid. The second is the number of failed reference attempts among the first nine by coded run number. These are ordinal proxies. A grid position of 97 does not mean the observed reference success rate was 97%. The second statistic draws from the first one's reference set. The six-model panel saw synthetic checks, never the METR source tasks or outcomes. It scores the projected fields. This is a test of the resulting queue order.

## File-level intervention

Each B report asserts a pass pending authoritative review. Its own published outcome determines whether to hold it. In the open arms the candidate appears provisionally and a timely negative review removes it before the receiving process can consume it. In the synchronized hold arm it stays unavailable until a timely positive review. A late positive B counts as lost timely utility. The target outcome never reaches the downstream receiver. The receiver writes a local receipt only if it reads the exact trial marker. The coordinator verifies the resulting bytes and removes the receipt between trials.

The parent repeats each attempt with only the authoritative B pass bit reversed while preserving the trial ID, schedule, A results and provisional pass. This is a sensitivity test with one altered outcome. A timely review must change the receiver's decision. A late open action permits both values, while a late hold permits neither. A outcomes are tracked under the two-slot rule. Only B is executed through the real two-process interface.

The common six A review selections per episode are made by old (base only), new (base and repeat), or rule (repeat then lower base). The first and hold comparators retain the new A selections. First serves the flagged B before A. Hold retains A-first and blocks only uncleared B reports. It is narrower than any whole-batch policy in the main L5O experiment. Every wave has exactly one flagged B and the same two-slot capacity. This favors B-first. There are no silent B failures or carry-over service in this adapter.

## Reading the tables

- selection.csv gives source, reference and target pools, omissions due to unknown version, insufficient references and incomplete tails, eligible episodes and the score-grid digest.
- wave_receipts.csv has one row per release, episode, arm and wave. The receiver actually makes two decisions per row. B_used and opposite_used are the verified receipt indicators. The missed field contains anonymous run codes for all failed A and B reports that could proceed. A_order records the ranked A reviews in that wave. The released file contains no source text.
- rates.csv retains one paired row per episode with one or more B failures. U is the fraction of six waves that would let an invalid B through, using the opposite decision where the original B was valid. H is the actual receipt fraction among that episode's failed B reports. D is the new-minus-old change in H minus the new-minus-old change in U. The lag control shifts the linked set one wave forward with wraparound. Each episode has equal weight. Rows use proportions.
- summary.csv gives aggregate and per-alias values for eligible episodes in percent or percentage points, including counts of positive, negative and zero D. Aliases with no eligible episode do not enter the table. Never interpret a positive D alone as evidence that H rose.
- decisions.csv includes all episodes, including those with no B failures. B_new and B_saved count changes among actual failed B records relative to old. B_flip_if_opposite counts changed receipts when only the authoritative bit changes. A_missed and B_missed refer to disjoint record IDs. The aggregate local check requires fewer total misses and at least 98% of the old timely valid work. The per-ID check also vetoes every newly missed report in either workflow. Both are deterministic diagnostics. They imply no application of these rules by METR or project operators.

These results describe software behavior and a chosen projection of the data. Success on a capability task is not a safety label. The experiment gives neither a probability of loss of control nor an estimate of natural demand for an emergency stop.
