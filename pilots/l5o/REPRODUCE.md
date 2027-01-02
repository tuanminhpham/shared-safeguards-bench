# L5O | Reproduction guide

Download the [study archive](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/L5O_Reproducible.zip) and verify the SHA-256 digest on the [report](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/#reproduce). The same files are available in the [source directory](https://github.com/tuanminhpham/shared-safeguards-bench/tree/main/pilots/l5o).

The package separates deterministic reconstruction, fresh CPU inference, new wall-clock measurements and native shadow verification. Do not send stop commands to a live system. All commands below start in the extracted **L5O** directory on Linux. Use an absolute working directory for generated results. A program refusal due to a failed assertion is a failed check. Do not disable assertions.

## 1. Rebuild all published numeric outputs without model weights

Tested on 64-bit Linux, CPython 3.12.16, NumPy 2.3.5, Bash, GNU coreutils, diffutils and GNU Make. Use the current compatible Python installation or install NumPy in a temporary virtual environment. Installation requires a package index or cached wheels. The actual replay uses no network or GPU.

```bash
set -euo pipefail
unset PYTHONOPTIMIZE
root="$PWD"
work=$(mktemp -d)
python3.12 -m venv "$work/base"
source "$work/base/bin/activate"
python -m pip install -r requirements.txt
bash replay.sh
```

The last line should start with "L5O offline replay complete". The following checks run.

1. Verify SHA256SUMS and local design and software digests. These are integrity checks, not independent registration or a guarantee of origin.
2. Reconstruct two-way conditional probabilities from all 2,640 stored next-token logit pairs. Check the model digests, prompt hashes, votes, seed and number of assignments. The grid has 110 cells per wording and model, with two answer orders per cell. Scoring and aggregation are in study/scores.py. Old uses z = −1, new uses z = 0 through 9. The primary is form 0. No episode labels enter ranking.
3. Recreate the complete input ledger, check the authorized version, ID and score, run single-evidence repair, verify random assignments, ordered queue states, allowable timing intervals and exact computation receipts. Measure differences from the two-slot timing model without dropping outliers. Verify engineering first, then test. Regenerate every file under outputs and compare bytes. An independent audit that does not import the study engine verifies both raw stages and every end-to-end ID in the shadow input.
4. Run a second local evaluation workflow on numerical METR records, including actual inter-process receipt tests and a separate verifier. Verify every native Inspect sample, then repeat the real Make gates and malformed-input controls from frozen data. An offline replay does not require the Inspect package.
5. The standalone HTML explorer is a convenience view. It is not a statistical input. Regenerate it with `python3 -B explorer.py "$work/L5O_Explorer.html"` and compare to the included HTML using `cmp L5O_Explorer.html "$work/L5O_Explorer.html"`.

## 2. Re-score six local checkpoints

Use a writable copy of this archive. Check the terms of every checkpoint. Weights are excluded. A suitable CPU build requires AVX2, FMA, F16C, AVX-512, VNNI, VBMI and BF16. Check `lscpu` and `python3 -c 'import os; print(sorted(os.sched_getaffinity(0)))'`. Provide eight accessible CPU cores, a C/C++ toolchain (GCC, G++, GNU Make and OpenMP), Python 3.12 headers, pip with wheel support, and at least 10 GiB of free disk including the build. The host had an AMD EPYC 9V45. The largest checkpoint is loaded alone. Adapting compiler flags to another host changes numerical comparability.

```bash
set -euo pipefail
unset PYTHONOPTIMIZE
root="$PWD"
work=$(mktemp -d)
python3.12 -m venv panel/.venv
py="$root/panel/.venv/bin/python"
"$py" -m pip install -r panel/requirements.txt -r panel/build-requirements.txt
bash panel/build.sh
bash panel/fresh.sh "$py" "$work/weights" "$work/fresh"
"$py" -B panel/compare.py "$work/fresh/records"
"$py" -B study/scores.py "$work/fresh/records" "$work/scores"
```

If the compatible runtime is already installed, set py to its absolute Python executable and skip building. The original run used an existing local build with the pinned files. panel/fetch.py checks every byte digest before scoring. It downloads only absent files from the fixed revisions over HTTPS. For offline scoring put the six verified files in the weights directory under the short names in column 1 of panel/MODELS.tsv with a .gguf extension. Do not silently change model, precision, terms or revision when a download fails.

The runner uses llama-cpp-python 0.3.16, seed 270711, n_ctx=n_batch=n_ubatch=512, eight CPU threads, no GPU offload and exact token-prefix reuse. It never samples a text completion. Each question admits the two next tokens A and B. The job records the two logits, prompt hash, prefix length and timing. Tiny differences in the kernel or prefix evaluation can move a tie. Inspect rank changes as well as binary vote differences. The conditional two-token score is neither a calibrated probability of failure nor an independent human review. The new evidence is synthetic. Presenting it has a measured cost and obtaining it from a real process has an unknown cost.

## 3. Run the clock again

Use a quiet host with a local temporary filesystem and six or more allowed cores. Three concurrent isolated process pairs use disjoint CPU affinities. The two stages include 120 development roots and 2,400 test roots. Every experimental row is reset before starting the next. Six waves use six independent reset replicas of the same logical episode, not six statistically independent episodes. Start and end timestamps in the raw files are measured in nanoseconds relative to the start of that trial. A snapshot records begin, end and allowed bit mask. A token is made available by an atomic replacement. The second process reads one snapshot, computes a separate inert arithmetic value for each visible ID and writes one verifiable receipt per nonempty batch. Nothing executes untrusted contents.

```bash
work=$(mktemp -d)
bash fresh_clock.sh "$work/clock_run"
cat "$work/clock_run/outputs/decision.json"
cat "$work/clock_run/outputs/paired.csv"
```

For a new timing run with new logits, keep the shell from section 2 and use a different directory.

```bash
bash fresh_clock.sh "$work/new_run" "$work/fresh/records"
```

The two commands above are alternatives. The timing re-run has no expectation of matching nanoseconds, observed admissions or exact decisions. Review counts, the 5 ms target, requested service sleeps of 2 ms and the 0.5 ms initial debt in the end-to-end measurement remain fixed. Do not substitute the ideal outcome for a discordant physical record. The 24 A reports define a scheduling budget. Only the four A reports in the designated wave are physically evaluated with 1, 2 or 4 B reports. Whole-parent outcomes in whole_parent.csv are a separate discrete calculation. All arms have the same offered number of reviews across a parent, not equal elapsed time or identical inference cost. Selective and closed hold behavior assumes that the reader consults the published state on every use.

## 4. Repeat actual native integration

The recorded Inspect run uses two 1,200-sample tasks with a non-generating solver and mock provider, after local inference and physical testing. There is no second LLM panel in this check. The native logs are normalized to sample records and aggregate receipts. Model and machine telemetry outside those outputs is omitted. Start with the archived clock, then optionally replace src with a fresh run's shadow_input.csv.

```bash
set -euo pipefail
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
s=$(mktemp -d)
src="$PWD/outputs/shadow_input.csv"
python3.12 -m venv "$s/env"
"$s/env/bin/python" -m pip install -r shadow/pinned.txt
"$s/env/bin/python" -B shadow/native.py "$src" "$s/native"
python3 -B shadow/exercise.py "$src" "$s/native" "$s/native"
python3 -B shadow/verify.py "$src" "$s/native"
```

The last comparison against frozen outputs applies only with archived inputs. Omit that final command for a fresh clock. The exercise program independently checks the new native record and runs Make against it. A BLOCK prevents the local follow-on target from running. INVALID is a data-integrity failure. A PASS is only the corresponding experimental rule's result.

The other adapter uses Python unittest and separate receipt verification. Run `python3 -B transfer/workflow.py outputs/profiles.csv "$s/transfer"` and `python3 -B transfer/check.py outputs/profiles.csv "$s/transfer"`. The two public releases can overlap. See transfer/README.md for provenance, role splits, the optional source check and the limitations of this numerical projection.

## 5. Interpret measurements

- PLAN.md, MEASUREMENT.md and SUPPLEMENT.md define the protocol. Seeds are 270711 for inference, 270712 and 270713 for the development and test generators, 271714 and 270714 for trial order, 270715 and 270716 for 10,000 bootstrap draws. Three lanes use root index modulo 3. Batches are logical splits of randomized timing experiments. Only the two Inspect jobs run successively.
- outputs/test_inputs.jsonl.gz and test_roster.csv preserve every observation and selection. A carries pass count, disagreement count, hidden tie key and the actual identity, version and result. B carries a synthetic detector flag, tie key and actual record. The first B flag is noisy. Extra B require review, so four arrivals do not imply all four are flagged in every trial. Only B0 has the primary six-wave demand label.
- clock/ contains raw logs for three lanes per stage. Within each focal batch, bits 0–3 correspond to A IDs 4w through 4w+3 and bits 4–7 to B0 through B3. Probe uses bit 4 only for the endpoint. Other probe bits are inert placeholders. For every scheduled service, simultaneous reads must match one possible atomic state during the read window. The ledger contains no natural operator response times.
- outputs/paired.csv gives U, H, paired changes and D. Units are percent for rates, percentage points for changes. sim_lo and sim_hi give Bonferroni-adjusted limits for the three H2 metrics. Bootstrap over 1,800 roots with paired arms. The H3 contrast is a ratio of counts among invalid IDs, resampling roots within logical batch and critical/clean strata. The H3 gate additionally checks throughput and every lost ID. Multiple simultaneous claims on a single root are not independent. H3 is descriptive unless the preceding gates passed.
- outputs/policies.csv has measured focal events. miss is the count of invalid IDs used. episode_miss counts affected roots. miss_alerted, missA_unselected and missB_silent partition misses. lost_A and lost_B are relative to old. lost_to_first is relative to first. retain_pct is relative to old valid completions. test_exceptions.csv counts differences between observed and predicted whole masks, not necessarily changes to the primary B endpoint.
- Main outputs also include the sensitivity grid, histogram matches, total service time, workload accounting, exact adverse traces and the input to both native laboratory batches. See the dedicated audit, transfer and shadow guides for independent verification. This package provides no external authorization, human decision, third-party acceptance or evidence of prevented real harm.
