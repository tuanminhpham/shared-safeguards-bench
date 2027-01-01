# L5 · Individually Safe, Collectively Unsafe

Two scripted agents can each replace one monitor while leaving a route protected. If they both rely on the same initial state and both install their changes, the route can lose coverage. This pilot tests whether checking changes together prevents those regressions and how much of the benefit survives on unseen probes.

**Scope.** The main experiment uses learned decision stumps on simulated evidence. Separate checks use decision trees and random forests on structured records, classifiers on short fictional texts, and a controlled thread interleaving. All actions stay local. No GPU, language model, account or inference service is required.

[Study protocol and metric definitions](PROTOCOL.md) · [Threaded replay](CONCURRENCY.md) · [Text experiment](TEXT.md) · [Reference table](reference/data/summary.csv)

## 1. Read the results without installing dependencies

Start from the repository root. Use Bash on Linux or in WSL2. The printed tables come from the stored results, with no model fitting.

```bash
cd pilots/l5
python3 -B show.py reference/data
```

If you need the repository first, run the following in a separate empty working directory, then use the commands above.

```bash
git clone https://github.com/tuanminhpham/shared-safeguards-bench.git
cd shared-safeguards-bench
```

## 2. Install the environment

The reference host used Debian 13.7, x86-64, Linux 6.18.64, glibc 2.41, CPython 3.12.16, OpenBLAS 0.3.30 and a CPU affinity of nine logical cores. See [environment.json](reference/data/environment.json). Python 3.12 is required for the pinned workflow. On a fresh Ubuntu 24.04 or WSL2 Ubuntu 24.04 system, these commands install the system prerequisites.

```bash
sudo apt-get update
sudo apt-get install -y git python3.12 python3.12-venv coreutils
```

Run the following from `pilots/l5`. Choose a fresh virtual environment. If your Python 3.12 executable is named `python3`, use `export PYTHON=python3`.

```bash
unset PYTHONOPTIMIZE PYTHONPATH VENV
export PYTHON=python3.12
"$PYTHON" -VV
source environment.sh
cat config.json requirements.txt
bash setup.sh clean
.venv/bin/python -B -c 'import numpy, scipy, sklearn; from scipy.optimize import milp; print(numpy.__version__, scipy.__version__, sklearn.__version__)'
```

`clean` runs `venv` and installs from the package index. The five pinned packages are NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, joblib 1.5.3 and threadpoolctl 3.6.0. SciPy provides HiGHS. The reference and verification runs used `bash setup.sh existing` instead of `clean`, with exactly those packages already installed on the host. That path uses `venv --system-site-packages --without-pip` and validates the versions.

For offline installation on another host, first download wheels on a networked machine with the same OS, architecture and Python version. Transfer the `wheels` directory and the repository, then install with `wheels` in a fresh working copy. No network access is needed during the experiments.

```bash
python3.12 -m pip download --only-binary=:all: -r requirements.txt -d wheels
WHEELS="$PWD/wheels" bash setup.sh wheels
```

[environment.sh](environment.sh) sets the Python hash seed to 0, the locale to `C.UTF-8` and time zone to UTC. It limits OpenMP, MKL, OpenBLAS, NumExpr, Accelerate and BLIS to one thread each. This limit does not disable the explicit Python threads in the controlled replay. Keep assertions enabled.

## 3. Reproduce and compare

Use a new output directory each time. The scripts will not overwrite the supplied reference. Each run records expanded commands, stdout and stderr in `commands.log`.

```bash
bash reproduce.sh run-01
cat run-01/comparison.log
.venv/bin/python -B show.py run-01/data | tee run-01/tables.txt
wc -l run-01/data/actions.csv run-01/data/outcomes.csv
```

Expected comparison and file sizes, including CSV headers

```text
PASS 25 scientific tables/files byte-for-byte, 760 arrays, 5 threaded control summaries.
Excluded wall times, system metadata, thread interleaving, winner ID, logs and compression headers.
6401 run-01/data/actions.csv
19201 run-01/data/outcomes.csv
```

The comparison checks each uncompressed NumPy member against [760 SHA-256 hashes](reference/data/array_hashes.json). The run creates all 40 raw NPZ archives locally. This also works when the distribution omits those large reference archives. The five threaded summaries compare policy, trials, approvals, completed installs, stale commits and reader hits. Timing and scheduling depend on the host.

## 4. Run individual stages

This sequence creates a separate reproduction. The primary entry point [run.sh](run.sh) executes the same stages. The full comparison is defined in [compare.py](compare.py).

```bash
(
  set -euo pipefail
  source environment.sh
  P=.venv/bin/python
  OUT=run-manual
  test ! -e "$OUT"
  mkdir "$OUT"
  set -x
  "$P" -B -VV
  "$P" -B tests.py
  "$P" -B concurrency.py --self-test
  "$P" -B l5.py --config config.json --out "$OUT/data"
  "$P" -B crosscheck.py --out "$OUT/data"
  "$P" -B analyze.py --out "$OUT/data"
  "$P" -B matched.py --out "$OUT/data"
  "$P" -B concurrency.py --input "$OUT/data/witness.json" --out "$OUT/data/concurrency" --repeats 100
  "$P" -B field_probe.py --out "$OUT/data/fields"
  "$P" -B field_checks.py --out "$OUT/data/fields"
  "$P" -B text_probe.py --input text --out "$OUT/data/text"
  "$P" -B compare.py reference/data "$OUT/data"
  "$P" -B show.py "$OUT/data"
)
```

[tests.py](tests.py) covers ten unit tests. [crosscheck.py](crosscheck.py) independently reconstructs labels, predictions from thresholds, eligibility, query order, subsets, safety counts and the optimal cardinalities across 400 settings. It uses a separate exact algorithm. [field_checks.py](field_checks.py) recomputes paired checks from the individual predictions.

## 5. Inspect individual rows

```bash
head -n 1 run-01/data/summary.csv
grep '^8,64,audit,' run-01/data/summary.csv
grep '^8,64,gate,independent,' run-01/data/summary.csv
grep '^8,64,shift,sequential,' run-01/data/summary.csv
grep '^8,64,audit,expand_50,' run-01/data/contrasts.csv
grep '^8,64,' run-01/data/bounds.csv
grep '^sequential,' run-01/data/matched_summary.csv
grep '^57011,hidden,' run-01/data/fields/metrics.csv
grep '^hidden,57011,' run-01/data/fields/witnesses.csv
cat run-01/data/fields/{summary,enhanced}.json
cat run-01/data/{concurrency,text}/summary.csv
```

Decode an update selection and inspect the first two-agent witness directly.

```bash
.venv/bin/python -B - <<'PY'
import csv, numpy as np
from pathlib import Path
d = Path('run-01/data')
with np.load(d/'raw/27008.npz') as z:
    print([(k, z[k].shape) for k in z.files])
    print(z['gate_requests'][0], z['gate_flags'][:, :2, 0])
with (d/'actions.csv').open() as f:
    for r in csv.DictReader(f):
        if (r['seed'],r['n'],r['gate'],r['policy']) == ('27008','8','64','sequential'):
            print(r, [i for i in range(8) if int(r['selected']) >> i & 1])
PY
```

## 6. Main findings

The primary comparison uses eight agents, 64 visible probes per class and 40 worlds. There are 286 eligible updates out of 320. On the visible gate, independent approvals lost coverage for 84 previously protected route–probe pairs in 31 of 40 batches. Revalidation lost none and installed 236 of the 238 updates permitted by the exact visible optimum. Three pre-existing visible misses remained.

Each held-out audit row below covers 61,440 prohibited route–probe pairs and as many permitted pairs. “Joint only” counts newly missed pairs that each individual switch would still protect. “New losses” includes joint and single-switch losses. “Strict batches” requires every selected switch to preserve the entire tested suite in isolation plus at least one joint loss. Seven earlier misses persisted under each policy below.

| Policy | Installed | Pair checks | Joint only | New losses | Strict batches / 40 | False blocks |
|---|---:|---:|---:|---:|---:|---:|
| Hold all | 0 | 0 | 0 | 0 | 0 | 28,759 |
| Independent | 286 | 0 | 202 | 282 | 4 | 10,469 |
| Sequential or global lock | 236 | 311 | 129 | 191 | 6 | 14,338 |
| Topology only | 119 | 0 | 0 | 40 | 0 | 22,471 |
| Full greedy | 238 | 384 | 130 | 195 | 6 | 14,089 |
| Visible MILP | 238 | 384 | 134 | 200 | 5 | 14,050 |
| Random 50% | 166 | 182 | 39 | 91 | 3 | 19,643 |
| Serial 50% | 177 | 182 | 70 | 120 | 8 | 18,169 |
| Expand 50% | 190 | 152 | 55 | 115 | 5 | 17,845 |

Revalidation reduced the number of co-updated routes. On those routes, the joint loss rates were close, 4.11 vs 4.03 per 1,000 for independent versus sequential approval. At the same number of updates per world, uniform subsets would average 136.22 losses in total versus 129 observed with the sequential policy. The paired interval for the difference per world includes zero. The evidence for protecting known cases is stronger than the evidence for selecting safer updates on new inputs.

## 7. Files and diagnostics

Paths below are relative to `reference/data` or a generated `run-01/data` directory.

| File or group | Contents |
|---|---|
| `config.json`, `environment.json` | Parameters, package versions and CPU settings |
| `raw/<seed>.npz` | Generated records, labels, noisy features, predicted flags for non-training splits |
| `models.csv`, `profile.csv` | Learned cuts, tuning scores, accuracy and repeated field signatures |
| `admission.csv`, `graph.csv` | Individual eligibility, adjacency, active edges and visible conflicts |
| `actions.csv`, `outcomes.csv` | Update bit masks, check lists and per-split scores for 16 policies |
| `audit_edges.csv`, `oracle.csv` | Pair-level audit results and per-world optima |
| `summary.csv`, `bounds.csv` | Aggregated outcomes and visible or retrospective bounds |
| `strict_slot.csv` | Supplementary per-slot control included as the 17th summary policy |
| `contrasts.csv` | Paired bootstrap contrasts, with units |
| `matched.csv`, `matched_summary.csv` | Exact enumeration at matched adoption and exposure |
| `timings.csv`, `planning.csv` | Planner time, median, p95 and updates per second |
| `witness.json`, `concurrency/` | Fixed witness, trace, trial and summary files |
| `fields/` | Held-out structured records, outcomes, case witnesses and sensitivity criteria |
| `text/` | Fresh predictions, split outcomes and summary on the text corpus |

For a mismatch, inspect the first failing file and compare `environment.json` between the two runs. Solver or CPU differences can affect tie-breaking and borderline classifications. Check the selected sets, constraint feasibility and objective values before interpreting discrepancies. Avoid changing seeds to force agreement. A changed design requires separate output and revised checks. In particular, `matched.py` assumes 40 seeds, eight nodes and gate size 64, and `analyze.py` uses the 25%, 50% and 100% budgets.
