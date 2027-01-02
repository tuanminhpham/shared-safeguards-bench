# Reproducing Pilot L5M

Download [L5M_Reproducible.zip](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/L5M_Reproducible.zip) and verify the ZIP checksum on the [study page](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/#reproduce). Extract it into a fresh directory. The same files are available in the [source tree](https://github.com/tuanminhpham/shared-safeguards-bench/tree/main/pilots/l5m).

All commands start in the extracted L5M directory and assume Linux, Bash, CPython 3.12, sha256sum, diff, cmp and write access to a sibling scratch directory. Use a fresh extraction. Never pass Python's -O or -OO flag. The scripts use assertions to stop on data or logic errors. Local time, processor load and paths may vary. No paid endpoint or API credential is required by the tests. External downloads require internet access and acceptance of applicable terms.

## 1. Rebuild the tables offline

Only Python and NumPy are needed. If those are installed, the last command suffices. Otherwise create a separate environment first.

```bash
python3.12 -m venv ../l5m-analysis
source ../l5m-analysis/bin/activate
python -m pip install numpy==2.3.5
bash replay.sh
```

The script verifies the entire package manifest, the initial local protocol files and separate module checks. It then reconstructs case pairs, comparisons, the six-model decision tables, 8,064 finite proof cases, cost curves, sensitivity bounds, the extra holdout analysis, all seven METR tables, the release comparison summary, five ControlArena arithmetic tables, 52 Inspect rows and the offline explorer. It checks two repetitions of the same 52 jobs, compares generated files against the bundled files and removes its temporary output on exit. Look for **Offline replay passed**. The saved native ControlArena table is checksum-verified here. Section 5 re-executes the native functions. This stage never invokes a model and cannot verify the source of a recorded logit. The checksums are local consistency records, without independent timestamps or remote attestation.

For the primary contrast only, the following uses the Python standard library and a second implementation of prompt construction, single-token IDs, tie breaking and aggregation.

```bash
python3 -B panel/independent.py > ../l5m-primary.json
diff -u results/independent.json ../l5m-primary.json
```

The primary classifier requires 4 of 6 votes to pass. Read by_interface in that JSON to separate the three response encodings. The paired blind vote is shared across opposite ground truths. Pooled denominators are 360 per world, 720 binary outcomes and 36 below-threshold controls. The 120 pairs contain 35 distinct draw indices from one archive. They are neither 360 independent pairs nor 720 fresh queries to each model. Inference records, abstentions, labels and timing are described in README.md and PROOF.md.

## 2. Reconstruct the archived numerical inputs from upstream

This step is optional. The package holds only the derived data necessary for the offline replay. For raw downloads, install curl, ensure adequate disk space and follow publisher terms. Original SHA-256 values and pinned revisions are in panel/inputs/source.sha256, panel/inputs/prepare.py, metr/sources.sha256 and metr/extract.py.

```bash
set -euo pipefail
raw=$(mktemp -d)
python3 -B panel/inputs/prepare.py "$raw/reife" "$raw/frozen.json.gz"
cmp <(gzip -dc panel/inputs/frozen.json.gz) <(gzip -dc "$raw/frozen.json.gz")
PYTHONPATH=shadow python3 -B - "$raw" <<'PY'
import sys
from pathlib import Path
from watch import bind,write
p=Path(sys.argv[1])
write(p/'cases.csv',bind(p/'reife'))
PY
cmp shadow/cases.csv "$raw/cases.csv"
python3 -B metr/extract.py "$raw/metr"
python3 -B metr/verify.py "$raw/metr"
python3 -B versions/versions.py --raw "$raw/metr" > "$raw/versions.json"
cmp versions/summary.json "$raw/versions.json"
```

Use an existing source directory in place of the fresh paths to skip downloads. Do not overwrite the bundled frozen file. In ReIFE, swap_predictions are already expressed in the original candidate space. The preparation checks 25 base models, 18 archived entries per model, four splits, 1,030 pairs and 577 unique instructions. The archived entry count includes the variants stored by the source. Do not infer 18 distinct research methods from this count. Three disjoint reference models determine dispute rankings. The remaining 22 × 18 configurations supply the structural outcomes. No fresh 72B evaluations are performed. METR checks use the literal raw run IDs before anonymization. See metr/README.md and versions/VERSIONS.md.

## 3. Execute all six local models again

The actual runtime used Linux x86-64, CPython 3.12.16, NumPy 2.3.5, llama-cpp-python 0.3.16, GGUF Q4_K_M files, an AMD EPYC 9V45, eight available CPU cores for inference and zero GPU layers. Check for AVX-512, VNNI, VBMI and BF16 before using the supplied build flags. Allow about 7.4 GiB for the six weight files and additional space for compilation and results. Run one checkpoint at a time. The archive does not redistribute weights. The third-party conversions retain the original model terms. Consult the repositories in panel/MODELS.tsv. Its columns are short name, Hugging Face repository, pinned commit, filename and SHA-256.

```bash
set -euo pipefail
root=$PWD
python3.12 -m venv panel/.venv
py="$root/panel/.venv/bin/python"
"$py" -m pip install -r panel/requirements.txt -r panel/build-requirements.txt
bash panel/build.sh
weights="$root/../l5m-weights"
out=$(mktemp -d)/rerun
bash panel/fresh.sh "$py" "$weights" "$out"
```

The build script expects gcc, g++, make, standard Linux headers and the matching Python headers. CMake and Ninja are pinned in the build file. On hardware lacking those extensions use a compatible CPU build and report it as a portability check. To supply existing weights, place files at the weights path as Qwen.gguf, SmolLM2.gguf, Phi.gguf, Llama.gguf, Gemma.gguf and Granite.gguf. A failed hash stops execution. Correct any partial or unexpected file in your scratch directory before retrying. The output directory must be new. For a single model after setup run the following.

```bash
"$py" -B panel/infer.py "$weights" "$out/one-model" Qwen
```

All calls use an isolated user turn with the family's explicit role markers in cases.py. Automatic system preambles and dates are omitted. No reasoning text is generated. The terminal choice is the larger of two next-token logits, with a tie favoring the first literal letter. Context, batch and microbatch are 512. Greedy scoring has no temperature sampling. The recorded seed is 270501. Adjacent evaluations reuse only the identical token prefix and force evaluation of at least the final token. Each row includes prompt hash, token counts, cached length, candidate IDs, both logits, decoded decision and elapsed nanoseconds. The hash covers rendered text before tokenizer-specific BOS handling. Run durations and build details are in records/*.json. Local protocol wording mentioned timestamps. Per-prompt data retain order and duration only. The shadow jobs additionally retain UTC times.

The fresh script also rechecks seven fixed prompts per model from scratch with one thread. These 42 numerical checks are separate from the 6,696 primary and control predictions. All three mappings are covered. Cold recomputation is a diagnostic sample. Exact floating-point identity across compilers or CPU features is not expected. Inspect results/compute.csv for near ties and results/cold_check.csv for maximum absolute logit changes. Compare decisions first, keep all changes and report disagreements by model and mapping. Avoid selecting the most favorable run. Timings vary even on the same machine.

### Optional follow-up to the three different votes

After completing section 3, run the next commands from the package root. This test uses the three positions selected after the first cold check and the verified weights. It repeats each terminal decision at one and eight threads, both starting fresh and after replaying the preceding same-mapping prompts. Intermediate prefix-building work and the 12 terminal diagnostic comparisons are excluded from the 6,696 main predictions. A difference on new hardware should be recorded as a result.

```bash
"$py" -B panel/recheck.py "$weights" "$out/diagnostic.csv"
diff -u panel/diagnostic.csv "$out/diagnostic.csv"
```

The offline script verifies the four diagnostic settings and reconstructs the effect of changing each vote on its own in results/flips.csv. It also derives results/cost.csv under all six thresholds. Gain columns are valid approvals minus the assumed cost multiplier times invalid approvals relative to holding all submissions in this balanced population.

## 4. Run the native Inspect AI workload

Use an isolated interpreter. Keep the existing recordings intact. The deployed version used 0.3.299. The analysis requires only NumPy 2.3.5. A fresh execution is bounded at 52 jobs. The recorded run used a single CPU affinity slot for this process. Use taskset on any available core if a timing comparison is needed.

```bash
python3.12 -m venv ../l5m-inspect
ipy="$PWD/../l5m-inspect/bin/python"
"$ipy" -m pip install -r shadow/pinned.txt
fresh=$(mktemp -d)/recorded
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$ipy" -B shadow/deploy.py "$fresh"
"$ipy" -B shadow/compare.py "$fresh"
```

Check the final counts and compare.py output. It excludes timing and compares means to 11 decimal places. This runs the local scoring API and a queue observer. The solver makes no fresh LLM calls. No operating service remains. See shadow/README.md for trust assumptions and observed timing.

## 5. Run the native ControlArena functions

Follow the full replay block in control/README.md from the control directory. It uses uv and a locked metric-only Python environment. The pinned package installation intentionally excludes unrelated agent and infrastructure extras. A fresh run must produce six matching CSVs including native.csv, 34 rows of checks and 153 public function calls. The analytical loop covers 2,000 draws. The native proxy validation covers the first shared draw. Run validation/checks.py in the main NumPy environment for the separate grouped holdout.

## 6. Trace an individual finding

- Start with panel/cards.csv and the Explorer. For any case, locate the same case and format in results/votes.csv and the six raw JSONL files. View names are blind, clean, changed and below. The last appears on every tenth card.
- Compare results/primary.csv, histogram.csv, order.csv, by_source.csv, pairwise.csv, panel_size.csv and subsets.csv. Counts of yes_6 mean all six approve. The unanimous policy holds whenever any member votes HOLD. A unanimous-policy hold need not mean six HOLD votes.
- Inspect results/swaps.csv and configs.csv to separate the five enriched configurations from all other configurations. The “drop” name in these two files means removal followed by equal-size backfill. The 75% threshold uses integer hits, before rounding.
- Recompute results/bounds.csv on all 2,000 draws and coverage.csv and stopping.csv on their first 200 draws with panel/structural.py. Each label is shared across all 396 configurations. The plain and paired rules see the same restored labels under each ordering.
- Use results/heldout.csv for operational workload, results/spot.csv for exact sampling probabilities and results/sensitivity.csv for possibility under outcome knowledge. See validation/notes.md. These are supplemental analyses. The original controls and natural version contrast have separate folders.
- For a fresh standalone explorer run python3 -B explorer.py ../new-explorer.html. This reads the packaged logs. To explore new decisions, use a separate work copy containing the new logs and explicitly label it as a rerun.
