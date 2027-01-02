# Pilot L5L · Reproduction guide

## 1. Numerical replay

Extract the ZIP and enter L5L. The reference run used Linux x86-64, CPython 3.12.16, NumPy 2.3.5, Bash, sha256sum, cmp and diff. Use an existing environment with that NumPy version, or install once before going offline.

```sh
python3.12 -m venv ../l5l-python
. ../l5l-python/bin/activate
python -m pip install -r requirements.txt
bash replay.sh
```

The replay validates the package and local plan checksums, executes the validator tests, rebuilds every CSV in results/ from numerical inputs and local votes, and compares the HTML byte for byte. No network or checkpoint is needed after dependency installation. The reference CPU run used one BLAS thread in analysis. Minor floating-point differences across builds can alter the last decimal. Investigate any diff before treating an environment as verified. Use a separate output folder for experiments. Local checksums provide integrity checks, no independent timestamp. plan.md was recorded after source inspection and before the primary contrast. extension.md followed inspection of the primary outcomes. The deduplication checks, macro analysis, joint witnesses, integration work and priority.md follow-up are exploratory.

## 2. Check primary sources from scratch

From L5L, fetch the eight pinned ReIFE files or point to a populated directory. curl and internet access are required for missing files. A new extraction target must not already exist. The FaithBench originals are optional and separate.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p ../audit
python3 -B prepare.py ../raw ../audit/new.gz
gzip -dc data/frozen.json.gz > ../audit/expected
gzip -dc ../audit/new.gz | cmp - ../audit/expected
python3 -B main.py ../audit/tables
python3 -B verify.py ../audit/tables local/recorded ../raw
python3 -B robust.py ../audit/tables ../raw
python3 -B operations.py ../audit/tables
python3 -B priority.py ../audit/tables
python3 -B faith.py ../audit/tables
diff -ru results ../audit/tables
```

This also checks all local prompt hashes and recomputes the deduplication flags from text. See FAITH.md to verify the 15 FaithBench batches separately. Source filenames and digests are in source.sha256 and faith.sha256. The ReIFE swap predictions already refer to the original answer numbers. Mapping them twice would invalidate the comparison. As a cross-check, the target reproduces the four base scores in ReIFE Table 2 rounded to one decimal (90.5, 67.7, 82.5, 74.1). ReIFE reports 78.7 with equal split weights. Our primary score pools rows. See macro.csv for the equal-split version.

## 3. Optional new inference

Fresh inference is separate from replay. The reference system used Linux, eight CPU threads, no GPU, one restricted digit chosen by logits and two presentation orders for every Natural item. Use a CPU with the features required by local/build.sh, including AVX-512 BF16, or adjust compile flags and report that change. Install GCC, G++ and OpenMP support. Use Bash from L5L with the previous raw/ directory available.

```sh
python3.12 -m venv local/.venv
local/.venv/bin/python -m pip install -r local/build-requirements.txt -r local/requirements.txt
bash local/build.sh
read -r id repo revision file sha < local/MODEL.tsv
curl -fL --retry 3 -o ../audit/judge.gguf "https://huggingface.co/$repo/resolve/$revision/$file"
printf '%s  %s\n' "$sha" ../audit/judge.gguf | sha256sum -c -
local/.venv/bin/python -B local/score.py ../raw ../audit/judge.gguf ../audit/fresh
python3 -B main.py ../audit/fresh-tables
python3 -B verify.py ../audit/fresh-tables ../audit/fresh ../raw
diff -u results/local.csv ../audit/fresh-tables/local.csv
```

Never overwrite local/recorded. The output path for new logs must be absent. Timing, hardware, logits and near-tie decisions can vary with the build. Compare original_index, order and prompt_sha256 across the two decisions.jsonl files. The score script maps its own reversed presentation back once. Cached common prefixes are reused. Neither labels nor triage status appear in the prompts.

## 4. Trace one estimate and decision

- **cases.csv** identifies each comparison by split and zero-based index. For six base votes, let z be the smaller count of the two choices. Within each split of size n, withhold k = floor(n/10) from highest z down. At the boundary use the number still needed divided by the number tied as each case's omission probability w. Give each order one half of the case weight. If y is mean correctness, the retained numerator is the sum of (1-w)y. The same-size random numerator is the sum of (1-k/n)y. Pool numerators and divide their difference by 928, then multiply by 100. verify.py checks this contrast using exact rational arithmetic.
- **primary.csv, sensitivity.csv, triage.csv** report counts, error concentrations and paired contrasts. The lower and upper fields divide expected kept successes and kept successes plus unknowns by the full count. They describe missing outcomes, unlike tie_limits.csv, which bounds possible displayed scores. Cluster bootstrap uses 10,000 multinomial draws within split on exact instruction IDs, recomputing cutoffs and weights, seed 270112. The interval targets the contrast with matched random omission. Generalization to other populations is untested.
- **transfer.csv, trios.csv** vary the judge and protocol or all 2,024 trios excluding the main target. These are correlated checks. **gate_means.csv** applies thresholds to tie-averaged scores. **gates.csv** averages the outcomes of integer decisions across 2,000 common draws, seed 270113. These operations can disagree. The grid was specified in advance, with 75% selected for illustration after inspection. No threshold is an official safety policy.
- **tie_limits.csv, tie_gates.csv** use order statistics inside the boundary tie to minimize and maximize retained correct votes. They certify per-setting limits without enumerating all subsets. **joint_witnesses.csv** contains two feasible common sets attaining the global bounds of 5 and 12 new passes at 75%. They were constructed after seeing outcomes to verify attainability. They are excluded from the estimation procedure. The minimum and maximum observed over 2,000 random drawings need not be sharp.
- **simulation.csv, decisions75.csv, first_mask.csv** track shared filters and the count-preserving control. Draw a reserve of k items in each split, exclude it to form a baseline of 928, then replace k highly disputed baseline items per split with those reserve items. Compare the same reserve to random swaps. The reported percentiles describe variation across random draws, not sampling confidence. **robustness.csv** repeats the analysis keeping first occurrences of exact ordered pairs, unordered pairs or instructions within split. **macro_exact.csv** counts equal-split target threshold events by hypergeometric convolution of the boundary groups with zero, one or two correct votes.
- **recovery.csv, priority.csv** withhold the original reference on flagged IDs, preserve model decisions, then recover a single shared set of labels. Bound every unresolved binary score. Opposite order votes fix the score at one half. An unknown label on an order-stable comparison contributes interval width one. Choosing rows with the largest count of order-stable configurations therefore minimizes total remaining interval width at fixed count. Threshold uncertainty can behave differently. The priority rule uses predictions before reading any labels. See GATE.md for the standalone checker.
- **local.csv** uses the 200 newly logged choices. **faith_results.csv** is the separate, exploratory out-of-task check. See FAITH.md for its missing values and the binary label convention.

## 5. Check Inspect AI separately

Follow integration/README.md in its own environment. The main replay checks the integrity of these files but does not require or launch Inspect. Both optional scripts use its real Task, eval and mean aggregator with a local solver that replays archived choices. They send no prompts to an external service.


### Inspect AI commands

The test runs the public UK AISI [Inspect AI package](https://pypi.org/project/inspect-ai/0.3.299/) on 1,030 numeric records via `Task` and `eval`. Each of three archived model and protocol pairs has a full scorer and a second scorer returning `Score.unscored(reason="pending_review")` for 102 IDs from `results/first_mask.csv`. The three pairs include the primary target and two examples selected after seeing the results. The local solver never calls generation. The test sets `mockllm/model`, checks that reported model usage is empty and discards temporary logs.

Run from the L5L directory with Python 3.12 in Bash. Package installation requires a package index or wheel cache. The replay uses local files and requires no model keys.

```bash
python3 -m venv ../inspect-env
../inspect-env/bin/python -m pip install -r integration/requirements.txt
../inspect-env/bin/python -B integration/replay_inspect.py > ../inspect-observed.csv
diff -u integration/expected.csv ../inspect-observed.csv
```

Inspect correctly reports 1,030 completed samples in both conditions and explicitly distinguishes 928 scored from 102 unscored in the pending condition. Every native `mean()` matches arithmetic on the corresponding original IDs. This single draw differs from the average over possible boundary ties in the primary analysis. The final two flags apply the illustrative 75% threshold outside Inspect, once to the mean and once to the full reference score.

This verifies an aggregation mechanism. The review policy and the downstream decision rule are experimental choices. The example provides no evidence of a software defect, real deployment error, or external validation by AISI. A downstream consumer should inspect unscored counts and reconcile the original ID ledger before applying any full-set requirement.

### Equal counts, changed identities

Use the same Python environment for a second test. It reconstructs the first pre-swap roster, its targeted replacement and its random replacement in the simulation. Each actual Inspect run has 928 assigned, completed and scored cases. The three scorers use the same archived decisions whenever an ID recurs. No record is marked unscored in these three runs. The separate gate compares submitted IDs with the first roster.

```bash
../inspect-env/bin/python -B integration/swaps.py > ../inspect-swaps.csv
diff -u integration/swaps.csv ../inspect-swaps.csv
```

At the illustrative 75% threshold, Qwen2-72B arena_hard moves from 74.41% to 76.13% with targeted replacement, or to 74.73% with random replacement. Both changed rosters are invalid evidence for the original manifest. The application is responsible for comparing two evaluation versions. Inspect accurately reports each supplied set. This draw is a worked example, separate from the primary target and the simulation averages.


## 6. Rebuild the published page files from a repository checkout

Use CPython 3.12 with NumPy 2.3.5. From the repository root run the following command. The builder verifies the allowlist and checksums, regenerates the two downloads, all 23 public CSV files and the explorer data, then checks the archive digest in the static report. The repository builder is separate from the numerical replay in the ZIP.

```sh
python3 -B pilots/build_l5l_pages.py
```
