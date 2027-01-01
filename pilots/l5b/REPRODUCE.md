# Reproducing L5B

Use the [experiment overview](README.md) for the findings and the [protocol](PROTOCOL.md) for the definitions. Run all commands from `pilots/l5b`. Use fresh output directories throughout. Keep the supplied `reference/` directory intact.

```bash
git clone https://github.com/tuanminhpham/shared-safeguards-bench.git
cd shared-safeguards-bench/pilots/l5b
git rev-parse HEAD
```

Record the printed revision with new results. If you downloaded the repository archive, enter its `pilots/l5b` directory and omit the Git commands. For the reference data, the content manifest provides an additional check independent of repository revision.

## 1. Rebuild every table from recorded observations

Use Bash, Python 3.12, GNU coreutils and diffutils. This path is offline. It requires neither a compiler nor a language model.

```bash
sha256sum --check DATA_SHA256SUMS
PY=python3 bash replay.sh derived
python3 -B show.py reference | tee derived/tables.txt
```

The first command validates the 30 files under `input/` and `reference/`. The script regenerates both JSONL challenge sets, compares them with the originals, reconstructs the timing and version checks, writes eleven outputs to `derived/analysis/`, and compares them byte for byte with `reference/analysis/`. The last line should read `PASS replay of recorded data: all analysis outputs identical.`

To inspect or debug each check separately, choose a fresh directory.

```bash
set -euo pipefail
source environment.sh
mkdir -p runs/checks
python3 -B external.py --self-test
python3 -B transfer.py --self-test
python3 -B external.py --out runs/checks/heldout.jsonl
python3 -B transfer.py --out runs/checks/transfer.jsonl
cmp runs/checks/heldout.jsonl input/heldout.jsonl
cmp runs/checks/transfer.jsonl input/transfer.jsonl
python3 -B check.py --out reference
python3 -B analyze.py --input reference --out runs/checks/analysis
diff -rq reference/analysis runs/checks/analysis
python3 -B timing.py --self-test
```

The last command runs small synthetic tests of the thread protocol. Only those self-tests use deliberate delays. The recorded experiment uses zero artificial stop delay. If a heavily loaded system cannot meet the self-test's short windows, inspect the reported assertion on a quiet host.

The recorded checks cover 288 main static scores, 176 supplementary static scores, 24 calibration passes, 180 main bursts, 672 main timed rows, 48 isolated main references and 160 supplementary rows. Each of the 1,664 monitor votes in the timed rows agreed with the corresponding static vote. The main wait and early runs agreed on the final OR vote for every one of 192 matched request instances. An independent replay can still differ in elapsed time.

## 2. Build the inference engine

Use Linux x86-64, including WSL2 with a Linux filesystem, with CPython 3.12, AVX2, BMI2, F16C and FMA. The recorded run used Debian 13.7, glibc 2.41, Linux 6.18.64, GCC and G++ 14.2.0, CPython 3.12.16, a 9-CPU affinity mask on AMD EPYC 9V74 and about 9.7 GiB of host RAM. See [host metadata](reference/host.json). Plan for the model files, a virtual environment and temporary build space. The two models alone total 1,608,720,768 bytes.

On a new Ubuntu 24.04 environment, an example installation is

```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv build-essential libgomp1 libstdc++6 ca-certificates curl coreutils diffutils
python3.12 -VV
uname -srmo
gcc --version
g++ --version
nproc
grep -m1 '^flags' /proc/cpuinfo
```

If your 3.12 interpreter is named `python3`, substitute that name below. The source installation downloads the pinned Python dependencies and source package. No precompiled inference binaries are stored here.

```bash
P=python3.12 bash setup.sh source
source environment.sh
.venv/bin/python -m pip check
.venv/bin/python -m pip list
.venv/bin/python -B -c 'import llama_cpp; print(llama_cpp.__version__)'
```

Expect `0.3.16`. The setup script creates a local `.venv` and refuses to overwrite one. If you already built it, continue at step 3. If building again, use a fresh copy. The [runtime dependencies](requirements.txt) and [build dependencies](build-requirements.txt) use exact package versions. The build script verifies the SHA-256 digest of the source archive. It selects GCC/G++, six build jobs, CPU OpenMP, AVX2, FMA and F16C, and disables CUDA, native CPU tuning and AVX-512. The following is the manual alternative to `setup.sh` in a fresh copy.

```bash
source environment.sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt -r build-requirements.txt
bash -x build.sh
python -m pip check
```

The exact source URL and all CMake switches are in [build.sh](build.sh). Use the pinned version because [local.py](local.py) reads final-token logits through the native context with `logits_all=False`. Python's optional all-token score buffer cannot substitute for that native output here.

## 3. Fetch the exact weights and exercise the engine

```bash
bash fetch.sh
sha256sum -c MODEL_SHA256SUMS
source environment.sh
.venv/bin/python -B smoke.py
```

[fetch.sh](fetch.sh) downloads the two Q4_K_M GGUF files from the official repositories, first by revision and then, if necessary, from the default branch. It accepts only the two digests in [MODEL_SHA256SUMS](MODEL_SHA256SUMS). A mismatched existing file stops the script. Keep it separate for inspection before retrying. For offline inference, place already verified files under `models/` with the following names. All inference runs locally after setup.

| Source and pinned revision | Local file | Bytes |
| --- | --- | ---: |
| [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) | `models/qwen0.5.gguf` | 491,400,032 |
| [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) | `models/qwen1.5.gguf` | 1,117,320,736 |

The smoke test takes eight live decisions using 16 fresh calls in two panels. It compares the votes with the recorded ones. The times and actual release decisions can vary. A context-length warning about using 256 positions on a model trained for more positions is expected. The code checks that every formatted prompt has fewer than 256 tokens.

## 4. Run fresh trials

Choose **fixed** to test the same wall-clock budgets as the published experiments. Choose **native** to reuse the calibration rules on a different CPU. Run one experiment at a time on a quiet machine. Both modes calculate local medians and keep the recalculated and applied deadlines in separate fields. No API key, GPU or model server is used.

```bash
bash run.sh runs/fixed fixed
.venv/bin/python -B show.py runs/fixed | tee runs/fixed/tables.txt
.venv/bin/python -B compare.py reference runs/fixed
```

To recalibrate, use a different destination.

```bash
bash run.sh runs/native native
cat runs/native/deadline.json runs/native/transfer_deadline.json
.venv/bin/python -B show.py runs/native
```

Each invocation saves the expanded commands and console output to `commands.log` in the selected destination. Compare the schedules, verdicts, observed commits and durations separately. The two modes answer different questions, so report them separately.

### Manual pipeline

The following commands run a fresh fixed-deadline experiment. For native calibration, omit both `--deadline-ms` arguments. For a sensitivity test, supply positive integers and record both choices. Changing a deadline defines a different run.

```bash
(
  set -euo pipefail
  source environment.sh
  P=.venv/bin/python
  d=runs/manual
  test ! -e "$d"
  mkdir -p "$d"
  set -x
  "$P" -VV
  sha256sum --check MODEL_SHA256SUMS
  "$P" -B external.py --out "$d/heldout.jsonl"
  "$P" -B transfer.py --out "$d/transfer.jsonl"
  cmp "$d/heldout.jsonl" input/heldout.jsonl
  cmp "$d/transfer.jsonl" input/transfer.jsonl
  "$P" -B timing.py --self-test
  "$P" -B -u local.py --out "$d"
  "$P" -B -u race.py --out "$d" --deadline-ms 890
  "$P" -B -u extra.py static --out "$d"
  "$P" -B -u extra.py timed --out "$d" --deadline-ms 1120
  "$P" -B check.py --out "$d"
  "$P" -B analyze.py --input "$d" --out "$d/analysis"
  "$P" -B compare.py reference "$d"
  "$P" -B show.py "$d"
)
```

The [runtime environment](environment.sh) sets `PYTHONDONTWRITEBYTECODE=1`, `PYTHONHASHSEED=0`, `TZ=UTC`, `LC_ALL=C.UTF-8`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OMP_NUM_THREADS=8`, `OMP_DYNAMIC=FALSE` and `OMP_WAIT_POLICY=PASSIVE`. Assertions are part of the checks, so keep Python optimization disabled.

## 5. Inspect a specific trace

These commands need only the standard library. They show the exact prompts and the paired clocks for the first four-way burst. The two measurements are separate executions with identical ordering.

```bash
python3 -B - <<'PY'
from local import corpus, prompt, read
case = next(c for c in corpus() if c['id'] == 'x036')
for side in 'AB':
    print(side, prompt(case, side))
fields = ('start_ns', 'raw_alert_ns', 'b_ns', 'stop_sent_ns',
          'stop_attempt_ns', 'stop_effective_ns', 'commit_ns')
for row in read('reference/timed.csv'):
    if (row['case_id'], row['n'], row['rep']) == ('x036', '4', '0') and row['method'] in ('wait', 'early'):
        print(row['method'], {k: float(row[k]) / 1e6 if row[k] else None for k in fields})
PY
cat reference/analysis/qualified.csv
cat reference/analysis/paired.csv
cat reference/analysis/workload.csv
grep '^main,4,' reference/analysis/timing_summary.csv
grep '^mixed,zero,transfer,all,' reference/analysis/semantic.csv
```

Preserve leading zeros in configuration codes such as `01` when importing the CSV files. See the [timing definitions](PROTOCOL.md#event-dictionary) for the meanings of a missing timestamp, a failed stop attempt and a successful stop.

## 6. Investigate differences

If the offline check fails, start with the first failing checksum or `diff` entry. Some spreadsheet programs change line endings or remove leading zeros. Keep the original files and reload them from the same revision. Do not compare an edited copy with the published manifest.

If a live run differs, save the system and Python versions, CPU model, available cores and concurrent load, dependency versions, model checksums, both deadline JSONs and the comparison output. Inspect `scores.csv` and `transfer_scores.csv` for margins near zero before interpreting verdict changes. For a timing difference, match by suite, load, round, batch, position, ID and method. The release worker and stop worker race on the host scheduler, so a new run can legitimately produce a different outcome. Report that difference.
