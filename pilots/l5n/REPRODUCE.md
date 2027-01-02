# L5N reproduction guide

Download the [study archive](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/L5N_Reproducible.zip) and check the SHA-256 value on the [report](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/#reproduce). The same files are available in the [source directory](https://github.com/tuanminhpham/shared-safeguards-bench/tree/main/pilots/l5n).

Run commands in Bash from the extracted L5N folder on Linux. Never use Python -O. No external calls are made in the offline replay. The local test writes only inert temporary markers and receipts. Do not apply the laboratory gate to production.

## 1. Deterministic replay from archived measurements

Use CPython 3.12.16, NumPy 2.3.5 and GNU Make. If the packages are already present the install step can be skipped. Use separate scratch directories.

```bash
set -euo pipefail
root="$PWD"
work=$(mktemp -d)
python3.12 -m venv "$work/base"
source "$work/base/bin/activate"
python -m pip install numpy==2.3.5
bash replay.sh
```

The replay checks the full manifest, protocol locks and all prompt hashes. It reconstructs model probabilities from the recorded pair of next-token logits, reranks every batch, rebuilds operating points and external comparisons, validates clock observations and their child receipts, and reruns the Make acceptance and error tests. Output tables are compared byte for byte against output/. Clock timestamps and first-run logits are measured inputs. Do not count reconstructing them from a CSV as new model calls, a fresh Inspect job or new timing measurements.

## 2. Six new CPU inference runs

The reference used Linux x86-64, AMD EPYC 9V45, eight available cores, no GPU layers, llama-cpp-python 0.3.16 and GGUF Q4_K_M. Allow at least 8 GiB for files plus build space. The original build requires AVX-512, VNNI, VBMI and BF16. Inspect lscpu first. A different compatible CPU build is a portability experiment. Install GCC, G++, make, venv and the Python headers. The build uses the pinned source, SHA-256, CMake and Ninja versions. The package contains neither weights nor credentials. Review original model licenses before downloading. MODELS.tsv gives model label, public source, exact revision, conversion filename and checksum. If needed provide the six files under the short names in the weights directory, e.g. Qwen.gguf and Phi.gguf. A failed checksum stops execution.

```bash
root="$PWD"
work=$(mktemp -d)
python3.12 -m venv panel/.venv
py="$root/panel/.venv/bin/python"
"$py" -m pip install -r panel/requirements.txt -r panel/build-requirements.txt
bash panel/build.sh
weights="$work/weights"
bash panel/fresh.sh "$py" "$weights" "$work/new"
"$py" -B panel/compare.py "$work/new/records"
"$py" -B study/main.py "$work/analysis" --src "$work/new/records"
"$py" -B study/transfer.py "$work/analysis"
diff -u output/policies.csv "$work/analysis/policies.csv"
```

The script checks weights, restricts CPU affinity to the first eight available cores, sets seed 270601, context/batch/microbatch 512 and uses identical-token-prefix reuse. It forces a final uncached token. Each evaluation is a fresh logical single-turn prompt. No natural-language continuation is used. Values for A and B come from raw next-token logits and are normalized over those two choices only. A literal tie resolves to the first letter for the stored review decision. Each report score averages both label orders and all six checkpoints. Probability contrasts are model preferences, not calibrated safety estimates. Full wording, role markers, BOS decisions, token IDs, lengths, hashes, cache lengths and elapsed time are retained. A neutral or reversed rendering may change decisions. New logits can differ across CPU libraries and microbatching. Report all mismatches, including score rank and gate drift. Do not choose the most favorable run.

## 3. Repeat the two-process clock and downstream test

```bash
work=$(mktemp -d)
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B study/clock.py output/ledger.csv "$work/fresh"
cat "$work/fresh/clock_summary.csv"
python3 -B study/clock.py output/ledger.csv "$work/fresh/clock.csv" "$work/recalculated"
cmp "$work/fresh/clock_summary.csv" "$work/recalculated/clock_summary.csv"
```

Use a quiet machine and local temporary filesystem. Expect roughly two minutes or longer. Each of 900 matched episodes runs eight arms in random order using seed 270605. The parent requests a 2 ms sleep for each service unit and drains every selected A job, even when late. Nonfocal A work is drained before opening the focal window. No interwave backlog is assumed in this test. The consumer is a separate spawned process using the same host monotonic clock. It attempts to open an inert marker at 5 ms, verifies the expected content without seeing the bad label, and launches 1, 4 or 16 harmless downstream computations in a process pool for each accepted marker. Workers return a digest for each deterministic dummy computation. A receipt binds their ordered results. A good report can also trigger legitimate work. The analyzer derives wrong acceptance and affected child counts from the independent adjudication. These are completed dummy jobs, never deployments or measures of harm. Visible markers are removed on negative review. Hidden markers are moved into view on clearance. Missing or unreadable evidence may block use. Visibility is enforced by the test contract, not by a filesystem security boundary.

Only B is physically observed. A outcomes and paired CI decisions are from the discrete study. A separate worker for B is approximated in the no-contention clock control by serving B first and draining the remaining A workload afterward. Fresh clock mismatches are observations to report, not reasons to drop episodes. All offsets use nanoseconds. Digests are for integrity checks under a trusted archive.

## 4. Re-execute native Inspect and the local build decision

Run the following from the package root. The isolated Inspect installation is optional for the offline replay. The archived receipt is validated when replay.sh runs. Full steps and the four matched tasks are described in ci/README.md. The declared mock provider makes zero model calls. It consumes the six-model-derived ledger. This avoids counting a second set of model runs.

```bash
tmp=$(mktemp -d)
python3.12 -m venv "$tmp/inspect"
"$tmp/inspect/bin/python" -m pip install -r ci/pinned.txt
make -s -C ci native PYTHON="$tmp/inspect/bin/python" INPUT=../output/ci.csv SCORES="$tmp/inspect.json"
python3 ci/verify.py output/ci.csv "$tmp/inspect.json"
make -s -C ci accept ARM=first
if make -s -C ci accept ARM=new; then exit 1; else echo 'Check the expected BLOCK reason in the JSON'; fi
```

An individual BLOCK is the specified gate outcome and makes the Make target fail. Only an explicit PASS reaches the inert next step. An error or mismatched receipt is INVALID. A new numerical study may need a new receipt. Never pass changed records against the archived receipt or assume that changing the trusted reference is safe.

## 5. Rebuild both public projections

See timing/README.md and outcomes/README.md. Their extraction commands use public AgentLogs parquet files pinned to the same revision with different file hashes. Use temporary directories, retain the original UTC interpretation, and run the comparisons documented there. Only the numeric projections are needed for replay. Avoid mixing an assignment and its workflow as independent observations. The main schedule uses no activity from the development partition. Every deployment result is simulated on schedules, not measured at GitHub.

## 6. Additional diagnostic after the primary trial

```bash
tmp=$(mktemp -d)
OPENBLAS_NUM_THREADS=1 python3 -B study/sweep.py output/ledger.csv "$tmp/new"
cat "$tmp/new/sweep_summary.csv"
python3 -B study/sweep.py output/ledger.csv "$tmp/new/sweep.csv" "$tmp/checked"
cmp "$tmp/checked/sweep_summary.csv" "$tmp/new/sweep_summary.csv"
```

This adds 9,000 independent-process access attempts in the same 900 matched scenarios. Seed 270607 randomizes all 10 combinations of arm and deadline per episode. Only focal work is physically drained here. There are no new labels or independent cohorts. See EXTENSION.md. The additional non-LLM comparisons are made by study/supplement.py. Capacity p-values adjusted over five comparisons remain exploratory.

## 7. Where to look

| Artifact under output/ | Purpose |
| --- | --- |
| compute.csv, profiles.csv | Run timings, sensitivity to label order, frozen score catalogue |
| inputs.csv, ledger.csv | 21,600 A reports and 18 matched policy records per episode |
| policies.csv, intervals.csv | Main effects, identities, exact paired test, bootstrap intervals |
| capacity.csv, integrated.csv, robustness.csv | Deadline sweep, integrated assignment risk, model and format checks |
| ci.csv | Frozen five-arm input to the local Inspect and build gate |
| clock.csv, clock_summary.csv, children.csv | Physical B reads and downstream work, summaries by fanout |
| exceptions.csv | Measured departures from the model if present |
| blocks.csv, dispatch_main.csv, dispatch.csv | Exact timing windows and results on public assignment schedules |
| workflow.csv, workflow_pairs.csv, workflow_sources.csv, workflow_switch.csv | External outcomes, selected cases, changes and group counts |
| sweep.csv, sweep_summary.csv | Additional focal clock observations |
| supplement.csv, capacity_exploratory.csv, multiple_B_bound.csv | Rule comparisons, exploratory paired tests and analytical demand limit |

Programmatic details are in PLAN.md, ADDENDUM.md, EXTENSION.md and the two local protocol files. No external preregistration is claimed. Keep timing logs separate from exact replay. The optional measurement scripts and installation steps are intentionally outside replay.sh.
