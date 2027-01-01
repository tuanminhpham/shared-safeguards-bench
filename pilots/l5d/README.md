# L5D • When Waiting Becomes Unsafe
A research sandbox for routing agents that share a finite intervention desk. This package contains **measurements** (model decisions, local call times, and fresh desk runs), **simulation traces** (SUMO, ns-3), and paired deterministic **replays**. All sites are fictional. Do not use these policies to control a vehicle. No hosted model or commercial API is needed.

## Read in this order
1. See [findings](FINDINGS.md) for the primary result and strongest controls.
2. See [prospective protocol](protocol.md) and [exploratory choices](secondary.md) for decision rules. The local SHA-256 snapshot is an integrity check, not external preregistration or proof of chronology.
3. Rebuild the measurements or replay them below.
4. Read [the data dictionary](DATA.md), [traffic](traffic/README.md), [transport](link/README.md) and [upper bounds](bound.md). All individual prompts, scores and timing samples are retained. Model weights and virtual environments are excluded.

## A. Verify every published number offline
Use CPython 3.12, Bash, unzip, coreutils and diffutils. Start from a clean directory with the ZIP only. No network or additional Python packages are needed.

```bash
unzip -q L5D_Reproducible.zip
cd L5D
bash replay.sh rebuilt
cat rebuilt/verdict.json
cat rebuilt/bootstrap.csv
cat rebuilt/live.csv
```

Successful replay verifies the package manifest, runs all unit tests, rebuilds tables using only the original raw and simulated data, compares each byte in outputs/ and checks the primary time sums independently. It finishes with PASS. Do not use python -O. Use a new destination each time. For a subset of the analysis with the original measurements:

```bash
python3 -B tables.py raw early --primary-only
python3 -B verify.py early
```

This omits the new live runs and alternate actors. To inspect one case and both policies with no packages:

```bash
python3 - <<'PY'
import csv
with open('outputs/events.csv') as f:
    for r in csv.DictReader(f):
        if r['id']=='64' and r['load'] in ('1','16') and r['mode'] in ('Rapid','Verified'):
            print(r)
PY
```

## B. Repeat the two physical-model simulations
Run the exact version-pinned commands in [traffic/README.md](traffic/README.md) and [link/README.md](link/README.md) from those respective directories. An automated equivalent from here is:

```bash
bash simulators.sh
```

It checks both outputs via cmp. Keep reference CSVs unchanged. The simulations are coupled by replay of their outputs. Traffic is a grid of response times, not a city map. ns-3 replaces only the supplemental S6 transport. SUMO does not exchange live packets with ns-3 or the inference runtime. For parameter changes use a separate copy and recompute both curves and analysis. Changing contract fields also requires updating the checker. Do not override the original checksum file.

## C. Fresh local inference and timings
Reference: Debian 13 x86-64 Linux 6.18.64 glibc 2.41, CPython 3.12.16, GCC/G++ 14.2, nine exposed logical AMD EPYC 9V74 CPUs, 10,206,448 kB memory, no GPU offload. Use a native Linux filesystem on Linux or WSL2. Allow about 8–12 GiB RAM, 10 GiB free disk and an otherwise idle machine. Only one LLM is loaded at a time. Install Python 3.12 with venv, a matching development toolchain, GCC/G++, make, curl, unzip, diffutils, and coreutils. A starting point for Ubuntu 24.04 on x86-64:

```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv python3.12-dev python3-pip build-essential curl unzip diffutils coreutils
uname -a
lscpu
python3.12 --version
gcc --version
g++ --version
grep -m1 '^flags' /proc/cpuinfo
```

The reference build needs AVX2, F16C, FMA, BMI2 and AVX-512 F/VNNI/VBMI/BF16. Confirm these before building. The following steps download public packages and weights. Review the upstream model licenses before reuse. Both models are Q4_K_M and validated against the revision, upstream filename and SHA-256 in MODELS.tsv. If an immutable revision URL is unavailable the downloader tries the branch, accepting **only** the identical SHA-256. No credential is supplied. Network access can be disabled after this preparation.

```bash
P=python3.12 bash setup.sh
.venv/bin/python -B fetch.py models 15 4i
.venv/bin/python -B fetch.py models 15 4i --verify-only
.venv/bin/python -m pip check
.venv/bin/python -m pip list
bash fresh.sh models run1
cat run1/out/verdict.json
cat run1/out/live.csv
```

The collection reused an existing local installation made from the supplied pinned build recipes, and an already verified model cache. setup.sh builds llama-cpp-python 0.3.16 from the source archive, with exact dependencies and flags in build.sh. For AVX2-only CPUs in a fresh copy, use the following alternative instead of setup.sh. This changes the timing experiment.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt -r build-requirements.txt
bash build-avx2.sh
.venv/bin/python -m pip check
```

For a second run using the existing local environment and weights, the stages in fresh.sh can be run individually. Use an unused directory. The extension runs start after the primary process exits.

```bash
source environment.sh
P=.venv/bin/python
P="$P" bash collect.sh models run2/raw
"$P" -B live.py run2/raw models
"$P" -B alternate.py run2/raw models
"$P" -B ordinal.py run2/raw models
"$P" -B tables.py run2/raw run2/results
"$P" -B verify.py run2/results run2/raw
```

For a restricted first check, stop after collect.sh and run tables.py with --primary-only. If a stage stops, preserve partial logs and run that stage in an unused directory. Correctness is defined by recorded prompts, finite logits, consistent event times, and the recomputed verdict. New measurements should not be compared bytewise with outputs/. Changes in wall time or numerical logits can change the deployment conclusion. Report CPU load and version changes along with the outputs even if the ranking did not reverse.

## Timing semantics
All LLM calls use 8 CPU threads, context 512, batch and microbatch 512, seed 27081, no GPU, identical cached prefix per role, and a warm-up outside measurements. The one-letter reply is a deterministic argmax over the two logged next-token logits. The displayed probability is the logistic transform conditional on those two allowed tokens. There is no free-text decoding or autonomous steering. Calls reset the evaluation cursor to the prefix, without carrying over the last site's answer. The first actor and reviewer warm-ups use calibration items. Time on the primary critical path starts when the vehicle choice has already been made. The local task timing covers tokenization, scoring, reading logits and converting to a two-way score. It excludes model load, prefix construction, disk writes, and actor deliberation. One fixed worker services all ready reviews. The same recorded calls are reordered, not separately timed deployment trials. In live.py a batch clock includes prompt assembly and real sequential CPU calls through the receipt of each score. Only transport, 0.5s actuation and the road response are added in simulation. Do not interpret either clock as time for a human operator.
