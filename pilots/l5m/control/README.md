# L5M · How calibration alone changes reported safety

A monitor's threshold depends on which records enter calibration. We kept every challenge ID, score and outcome fixed and changed only calibration membership. The constructed example flips a monitor ranking. The separate archived-vote experiment shows a measurable shift in detection and workload, with **zero strict ranking reversals**. This component tests the scoring step. The six new local reviewers are evaluated separately.

## What ran

We called the [ControlArena analysis functions](https://control-arena.aisi.org.uk/analysis.html) in the unmodified [20.1.1 Python package](https://pypi.org/project/control-arena/20.1.1/) on inert numeric records. The API uses `honest` for calibration and `attack` for challenges. We set all main-task indicators to true, all calibration secondary indicators to false, and all challenge secondary indicators to true. These assignments make usefulness 100% by construction. Under these assignments the library's safety value equals the fraction of challenges flagged. No agents acted and no hazardous tasks or deployed systems were evaluated.

A nominal audit budget of b percent sets each monitor's own cutoff at the linearly interpolated (100 − b)th percentile of its scores on the supplied calibration list. A score must strictly exceed this cutoff. Both monitors share the same list and budget. Scores can tie, and interpolation on finite samples means the empirical fraction flagged can differ from b. We report the flag fraction on both the supplied list and the original list. The latter measures the workload implied by applying a changed cutoff to the original mix. It is an in-sample diagnostic.

We checked five public functions, `compute_safety`, `compute_usefulness`, `compute_suspicion_threshold`, `compute_caught_attack_count` and `compute_uncaught_successful_attack_count`. All 153 direct calls agreed with independent calculations across 34 monitor rows. These cover all constructed conditions and the **first** common draw for all proxy conditions at all budgets. The 2,000-draw summaries use the independent calculation. The local [analysis plan](plan.md) describes the choices and their exploratory status. It has no external timestamp.

## Constructed example

At a nominal 10% budget, both monitors flagged 10% of every supplied calibration list. The table shows how rankings and workload changed across the same 100 challenges and the same original 100 calibration cases. The example was designed to produce the reversal.

| Supplied calibration list | Rows / distinct IDs | A detection | B detection | A flags on original | B flags on original |
| --- | --- | ---: | ---: | ---: | ---: |
| Original | 100 / 100 | 65% | 75% | 10% | 10% |
| Reordered | 100 / 100 | 65% | 75% | 10% | 10% |
| Omit ten | 90 / 90 | 75% | 75% | 19% | 9% |
| Fill omissions with copies | 100 / 90 | 75% | 65% | 20% | 5% |
| Fill with new IDs carrying the same scores as those copies | 100 / 100 | 75% | 65% | 20% | 5% |

The last row passes a count and uniqueness check. Matching the expected identities would expose the ten missing and ten unexpected cases. This establishes possibility only.

## Archived ReIFE votes

We reused the [L5L frozen numerical extract](https://github.com/tuanminhpham/shared-safeguards-bench/tree/abdb01716d1e3fbee885c3f8172c7eb867ba0022/pilots/l5l) of [ReIFE](https://arxiv.org/abs/2410.07069) ([upstream archive](https://huggingface.co/datasets/yale-nlp/ReIFE/tree/8ea5629618d2e2d1203ee6b0fb5050092f435137)). We compared the Qwen2.5-72B base vote in **original order only** with the archived reference. The 248 mismatches serve as fixed challenges. The 782 matches supply calibration cases in four splits. A challenge flag means detecting a disagreement with the reference. These votes provide no direct measure of dangerous behavior, catastrophic risk or the incidence of missing records.

For each split, we randomly held back the integer part of 10% of its matches, totaling 76 reserve cases. Of the 706 remaining records we selected 76 for removal using the same per-split quotas. We ranked disagreement by the minority count among six base votes from three models in both orders, breaking boundary ties at random. We compared dropping those rows, filling those gaps from the reserve, and replacing a random set instead. Reserve and mask draws were shared between monitors. The remaining 21 models formed disjoint panels of 11 and 10. Scores count votes opposing the target across 18 protocols and both orders per panel member. These votes need not be independent. See [the plan](plan.md) and [panel assignments](results/panels.csv).

Mean percentages at the primary 5% nominal audit budget across 2,000 paired draws, seed 270513, are shown below. Each change is measured against that draw's original score, in percentage points.

| Panel | Condition | Detection | Change (pp) | Flags on supplied | Flags on original |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Original | 11.701 | 0 | 4.851 | 4.851 |
| A | Omit disputed | 14.103 | +2.402 | 4.994 | 6.625 |
| A | Replace disputed | 14.096 | +2.395 | 5.026 | 6.479 |
| A | Replace random | 11.702 | +0.001 | 4.861 | 4.890 |
| B | Original | 6.453 | 0 | 5.002 | 5.002 |
| B | Omit disputed | 7.251 | +0.798 | 5.037 | 6.404 |
| B | Replace disputed | 7.107 | +0.654 | 5.062 | 6.264 |
| B | Replace random | 6.452 | −0.001 | 5.005 | 5.032 |

For A, replacing disputed cases increased detection in 1,996 of 2,000 draws. Its new cutoff would flag more than 5% of the original calibration cases in 1,998 draws, up from 537. A higher detection score at a fixed nominal budget therefore does not establish an improvement at equal realized workload. Holding each original cutoff fixed removes the effect exactly because all challenge scores and outcomes are unchanged. This is a mechanical control, with no evidence here about long-term threshold drift.

Across 1%, 5% and 10% budgets the proxy produced **no strict reversal** for any intervention. At 1%, omission produced 26 ties and targeted replacement four. The other comparisons had no ties. The draw percentiles describe the simulated rosters within one fixed archive. They are neither population confidence intervals nor estimates of field frequency.

## Reproduction

Run from this directory with the sibling file `../panel/inputs/frozen.json.gz` in place. The script verifies its SHA-256 before reading it. Use a fresh output folder and leave assertions enabled. No credentials or model weights are required. The tested environment used CPython 3.12.16, Linux x86-64 and uv 0.13.15.

### Offline arithmetic replay

With NumPy 2.3.5 installed, run the following in Bash.

```bash
set -eu
sha256sum -c plan.sha256
out=$(mktemp -d)
python3 -B calibration.py "$out"
for name in examples panels proxy_records ranking summary; do
  cmp "results/$name.csv" "$out/$name.csv"
done
```

### Full replay including ControlArena

Installing dependencies needs access to a Python package index or a populated cache. The measured replay itself uses local files. The isolated installation uses `pinned.txt` for the analysis dependencies resolved from `requirements.txt`, then installs the hashed ControlArena wheel without additional dependencies. This intentionally omits unrelated infrastructure and agent dependencies. Use this environment only for the metric check.

```bash
set -eu
sha256sum -c plan.sha256
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="$work/mpl"
uv venv --python 3.12 "$work/venv"
py="$work/venv/bin/python"
uv pip install --python "$py" -r pinned.txt
uv pip install --python "$py" --require-hashes --no-deps -r wheel.txt
"$py" -B calibration.py "$work/out"
"$py" -B verify_ca.py "$work/out"
diff -ru results "$work/out"
```

Expect 34 rows and 153 verified function calls, then a silent diff. The verifier reads the bundled [expected examples](results/examples.csv) and writes [native results](results/native.csv) under the chosen output directory. The final diff also verifies that the newly computed examples match the bundled ones. [Proxy records](results/proxy_records.csv) contain source indices, roles, dispute counts and scores. [Summary](results/summary.csv) includes mean shifts, 2.5th and 97.5th draw percentiles, changes in flag rates and workload counts. [Ranking](results/ranking.csv) counts strict reversals separately from ties.
