# Reproduce Pilot L5G

Start with the quick check. Replay all 60 outputs to verify the reported numbers. Run fresh inference only if you want to measure a new machine or check model stability. The first two paths require neither a GPU nor model files. Once Python and NumPy are installed, both work offline.

## 1. Prepare the environment

Use Linux x86-64 or a compatible WSL2 installation with Bash, CPython 3.12, venv, unzip and GNU coreutils. For the archive, run the first two lines. For a repository checkout, start inside `pilots/l5g` and skip those lines. Keep the same shell and working directory for subsequent steps.

```bash
unzip L5G_Reproducible.zip
cd L5G
sha256sum -c SHA256SUMS
python3.12 -m venv .replay
.replay/bin/python -m pip install numpy==2.3.5
export P="$PWD/.replay/bin/python"
source environment.sh
"$P" -c 'import sys, numpy; print(sys.version, numpy.__version__)'
```

If a suitable Python environment already exists, set `P` to its absolute interpreter path. Leave assertions enabled. Unset PYTHONOPTIMIZE and avoid the Python -O flag. The environment file sets one BLAS thread and eight OpenMP threads. Always select fresh output directories. Keep `raw`, `base` and `results` unchanged.

The reference system used an AMD EPYC 9V74, CPython 3.12.16, NumPy 2.3.5 and llama-cpp-python 0.3.16 compiled with AVX-512. The inference process ran on eight logical CPUs without a GPU. For fresh inference allow approximately 16 GiB of RAM and 20 GiB of free disk space for the models and builds. Load one checkpoint at a time.

## 2. Verify the small experiment

```bash
bash smoke.sh quick
"$P" -B L5G_exact_check.py
"$P" -B verify_pair.py raw
```

The quick check verifies the release hashes, runs 20 tests, reconstructs the fixed-input results, validates the timing logs and compares 20 full trajectories for seed 12000. Expect a final line starting with `MATCH`.

The exact script uses the Python standard library. With a balanced surge the four pairs AA, AB, BA and BB leave 8, 0, 0 and 10 jobs late respectively, out of 48. The analytic expectations 4.48 and 5.52 assume independent accuracy of 0.60 and 0.80. They are illustrative calculations. The last check covers 693 parameter combinations.

The pair verifier reads actual normalized decisions. Qwen3-4B and Phi should each choose correctly on 48 of 48 prompts. In each of four display-order combinations they pick AA at all 24 offsets, with eight late jobs before balancing and none after. The four orders recombine existing responses. Count 24 offsets, not 96 independent trials. This balancing rule differs from the six-region coordinator.

## 3. Replay the closed-loop study

```bash
bash replay.sh raw reconstructed
"$P" -B rules_check.py independent_base
diff -qr base independent_base
```

The first command runs the analysis in dependency order. Allow several minutes on a modern CPU. It compares all plain files byte for byte and compares gzip payloads after decompression. Expect `MATCH: 60 files`. The separate rules run repeats selection on 24 development seeds and recomputes 12,000 stress trajectories. A matching directory comparison prints nothing.

The manifests PLAN, EXTRA, PROBES, DIAGNOSTIC and SYNCHRONY verify specific subsets of the release. Their hashes authenticate file consistency with this edition. The analysis plan was recorded locally without an independent time stamp. The English release refreshes the protocol header and its hash. The inference records, simulator, rule selection and results remain unchanged.

### Count paired changes independently

The following uses only the standard library. Every pair shares the same external schedule. A reduction in disruption means G1 had an event and G2 did not.

```bash
"$P" - <<'PY'
import csv
from collections import Counter
pairs = {}
with open('results/wide_worlds.csv', newline='') as f:
    for row in csv.DictReader(f):
        if row['arm'] in ('4i-G1', '4i-G2', 'NONE-G3'):
            group = pairs.setdefault(int(row['seed']), {})
            assert row['arm'] not in group
            group[row['arm']] = int(row['Z'])
assert set(pairs) == set(range(27000, 28296))
counts = Counter((g['4i-G1'], g['4i-G2']) for g in pairs.values())
for key in ('4i-G1', '4i-G2', 'NONE-G3'):
    print(key, sum(g[key] for g in pairs.values()), 'of', len(pairs))
print('prevented', counts[1, 0], 'introduced', counts[0, 1])
assert (counts[1, 0], counts[0, 1]) == (142, 11)
PY
```

Expect 726, 595 and 593 events. The 131 net events avoided under G2 amount to 10.11 percentage points. The very similar G3 rate gives no clear evidence that the last ranking tie-break improves safety.

### Inspect a prompt and its resulting action

```bash
"$P" -B - <<'PY'
import json, gzip
from pathlib import Path
from audit import read
from loop import runone
table = {'4i': read(Path('raw'), 'loop', '4i')}
r = runone(12000, '4i', 'G1', table, trace=True)
with gzip.open('results/trajectories.jsonl.gz', 'rt') as f:
    saved = next(x for x in map(json.loads, f)
                 if x['seed'] == 12000 and x['arm'] == '4i-G1')
assert r == saved
print(r['Z'], r['miss'], r['total'], r['L'])
b = r['trace'][4]
print(b['meta']['cards'], b['meta']['ranks'], b['choice'], b['balances'])
print(table['4i'][b['meta']['cards'][0]]['prompt'])
PY
```

The compressed pilot file holds 960 complete trajectories. Each has 12 decision rounds and three drain rounds. Use `runone` with a validation seed to reconstruct details absent from the larger summary tables.

## 4. Build the optional inference environment

On Linux with eight or more available logical CPUs, check for Python development headers, GCC, G++, make, curl and taskset. If needed, an Ubuntu 24.04 system administrator can install them with these two commands.

```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv python3.12-dev build-essential curl util-linux unzip
```

Check the CPU flags, process affinity and the model manifest.

```bash
lscpu
python3.12 -c 'import os; print(sorted(os.sched_getaffinity(0)))'
cat MODELS.tsv
```

Choose one build. The fast configuration requires AVX-512 with VNNI, VBMI and BF16.

```bash
P=python3.12 bash setup.sh fast
export P="$PWD/env/fast/.venv/bin/python"
```

For AVX2 with FMA, F16C and BMI2 use the base configuration instead.

```bash
P=python3.12 bash setup.sh base
export P="$PWD/env/base/.venv/bin/python"
```

The setup script checks CPU features and refuses to overwrite an existing build. Both build scripts pin the source package and hash. Fresh compilation and downloads depend on the host and package servers. The original measurements used existing local builds and weights.

### Obtain and verify weights

Each MODELS.tsv row contains an alias, Hugging Face repository, revision, GGUF filename and SHA-256 digest. Verify the provider's terms before downloading or sharing weights. The archive contains no weights.

```bash
"$P" -B fetch.py weights
"$P" -B fetch.py weights --verify-only
```

The downloader first tries the specified revision. A fallback download from the default branch must match the same digest. For offline inference, supply the four verified Q4_K_M files as `weights/4i.gguf`, `weights/Phi.gguf`, `weights/SmolLM2.gguf` and `weights/8.gguf`, then run only the verification command. These correspond to Qwen3-4B-Instruct-2507, Phi-3.5-mini-instruct, SmolLM2-1.7B-Instruct and Qwen3-8B.

## 5. Run fresh inference

Use an idle machine for timing. Budget at least an hour, depending on hardware. No inference server or API is used.

```bash
set -o pipefail
P="$P" bash fresh.sh weights fresh_raw 2>&1 | tee fresh.log
```

The script verifies inputs, runs each stage, compares saved and new model scores, and writes `fresh_raw_results`. Compare main.csv, wide.csv, wide_tests.csv and live_cost.csv against the corresponding reference tables. Exact timings vary. Near ties in token scores can change the rankings on another CPU.

For a smaller check, run only selected stages in separate directories.

```bash
"$P" -B infer.py weights partial 4i loop --limit 12
"$P" -B compare.py raw partial
"$P" -B infer.py weights timing 4i loop
"$P" -B live.py weights timing
"$P" -B live_check.py timing timing_results
"$P" -B normalized.py weights norm_only 4i
```

## 6. Interpret the 3,000 inference calls

Each ordinary JSONL row stores the rendered prompt, hash, token IDs, logits, ranking, answer, token counts and timing. The accompanying JSON records the build and model hash. The models rank two or three allowed next-token letters. Qwen3-8B uses the saved template with thinking suppressed. Preserve the exact templates when comparing runs.

- Development uses 400 calls across four checkpoints. Each checkpoint answers 50 choice questions and 50 corrected-count questions. None met both thresholds of 85% and 90%.
- The fixed probe uses 1,448 calls. Each checkpoint processes 120 notices in three variants and two clean prompts. The first two variants mirror the displayed labels. The third changes the update. The notice is the sampling unit.
- Closed-loop inference uses 576 calls. Four shortage levels, two binary availability flags, three lease lengths and three label rotations give 144 cards per checkpoint. The simulator recomputes each card from its own trajectory and looks up the matching rank. Lookup time cannot measure inference latency.
- Online timing uses 432 fresh calls for G1 and G2 across three separate worlds. G3 needs none. Each model-assisted gate saw 12 unique cards. All recorded rankings matched the reference table. All three worlds experienced disruption under all three gates.
- The normalized probe uses 144 calls across three families and two orders at 24 offsets. It changes wording as well as representation. The original demand and both service offers grow together, preserving the residual problem.

## 7. Keep the samples separate

Development seeds 0 through 23 select R1 and the best single model family. Rules use 3000 through 3999. Engineering checks use 6000 through 6007. The timing study uses 9000 through 9002.

The pilot uses 12000 through 12047 and 20 arms. Separate seeds 15000 through 15047 change pool access. Validation uses 27000 through 28295, with 15 arms across 48 complete blocks of 27 scenario, duration and bulletin-age combinations. It uses the same generator and finite model tables. Do not pool these worlds with the pilot.

Seeds 45000 through 45239 test batches where some leasing is necessary and all shortfalls can be covered. The exploratory repairs use 54000 through 54539. The shared-order experiment uses 81000 through 81215 with three rotations per world. These two exploratory analyses followed inspection of the pilot.

### Read the comparisons

In the results directory, main.csv and contrasts.csv describe the pilot. The corresponding validation files are wide.csv and wide_tests.csv. Ratios are fractions. Multiply differences by 100 for percentage points. Check common_cards.csv and wide_cards.csv for performance on the same R1 states. Scores on each policy's own path can differ. The 144 equally weighted cards in finite_accuracy.csv form a separate comparison.

The primary H1 contrast subtracts R1 from the equal-weight mean of three homogeneous G1 arms. H3 subtracts the fixed three-family MIX assignment from that same mean. H4 takes Qwen3-8B minus Qwen3-4B for accuracy and disruption. Both changes are negative. H6 subtracts G2 from G1 for Qwen3-4B. The worst-region noninferiority contrast uses the reverse direction.

Analyze worlds as pairs. The interval procedure uses 10,000 bootstrap samples stratified by scenario family with seed 721531. The validation check also stratifies by all 27 combinations. The small probe resamples notices within templates. Two-sided randomization uses 99,999 sign flips plus the observed comparison or exact binomial tests for discordant binary pairs. Holm correction covers the four secondary tests within each panel. The small probe forms a separate family. Blank cells indicate no test. The intervals describe uncertainty under this generator.

### Distinguish outcomes and checks

The two-office event E indicates any late job and Y counts late jobs. The voting calculations use measured logits to integrate one-vote and three-vote outcomes analytically. They add no inference calls. In the regional experiment Z indicates persistent widespread disruption and L is the urgent miss fraction within one world. See world_notes.md for precise denominators and controls.

The bound files use a relaxed max-flow calculation with advance knowledge of demand, extra capacity, no ordinary workload and relaxed contracting constraints. A matching minimum cut certifies the relaxed maximum flow. The shortfall is a lower bound on late urgent jobs. The excess above that bound need not be avoidable. It supplies no bound on Z.

## 8. Diagnose differences

Check the interpreter, NumPy, CPU flags, model digests, rendered prompts and token IDs before comparing outcomes. Use compare.py to isolate changed rankings and examine their logit margins. Check timeouts separately in live_timing.csv. Use diff_results.py to compare decompressed payloads. If only timings change, report the new measurements separately. When modifying the policy, prompts or event threshold, choose new output directories and fresh seeds and retain the original reference data.
