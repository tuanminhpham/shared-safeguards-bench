# O5 | Local decision replay in Inspect AI and GNU Make

This module tests a concrete software decision on two sequential laboratory batches. A change that reduces the total number of missed reports can expose a report previously protected. The strict check compares identities. The aggregate check ignores this condition. Both use the same numerical input and require the same valid-work floor. See [PROTOCOL.md](PROTOCOL.md) for the lock and scope. All steps are local and the next stage is an inert arithmetic check. Nothing is deployed.

## Offline verification

Use Linux, CPython 3.12.16, GNU Make and coreutils. Run from the **shadow** directory. No packages or model files are needed for this replay.

```sh
unset PYTHONOPTIMIZE
sha256sum -c PROTOCOL.sha256
python3 -B verify.py
```

This reruns the decision programs, recomputes every normalized native score independently, checks receipts, and compares all generated tables against the preserved files. To supply a rebuilt input or a new set of native results, use `python3 -B verify.py /path/to/shadow_input.csv /path/to/native_folder`. The optional arguments default to `../outputs/shadow_input.csv` and `recorded/`. A new physical execution may change decisions and is not expected to match archived data.

## New native run

With a network connection for installation or a compatible wheel cache, recreate the environment outside the archive. The environment pins are from the local Inspect installation and include transitive dependencies.

```sh
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
python3.12 -m venv "$d/venv"
"$d/venv/bin/python" -m pip install -r pinned.txt
"$d/venv/bin/python" -B native.py ../outputs/shadow_input.csv "$d/native"
python3 -B verify.py ../outputs/shadow_input.csv "$d/native"
```

The two tasks use the native Inspect evaluator with the mock model provider, a no-generation replay solver, a custom multi-metric scorer and sample logging. Each task has 1,200 sampled root records. The six paired policies in a record share one baseline, so 14,400 policy comparisons represent only 2,400 root episodes. No inference, model training or remote service is required by these tasks. The separate model-ranking stage is upstream.

For a new dataset that satisfies the locked schema but has different measurements, use a fresh directory that does not exist yet and substitute the appropriate input path. This produces new results without expecting the historical scores to match.

```sh
"$d/venv/bin/python" -B native.py "$input" "$d/other"
python3 -B exercise.py "$input" "$d/other" "$d/other"
```

## Inspect one decision

```sh
make -s advance ARM=new BATCH=1 RULE=aggregate
make -s advance ARM=new BATCH=1 RULE=strict
```

A gate prints one JSON result. PASS runs the next program and produces a second JSON record. BLOCK and INVALID terminate Make with a nonzero status before the dependent target. Check the status in the first record to distinguish an intentional veto from invalid evidence. The gate can also be invoked as `python3 -B gate.py ../outputs/shadow_input.csv recorded 1 new strict`. Its direct exit codes are 0, 1 and 2, respectively.

## Files and interpretation

- `recorded/samples.csv` contains all sample IDs, the SHA-256 checksums of canonical numeric inputs and all 30 per-sample score values exported from the native logs. The scores count missed IDs, newly missed IDs in A and B, rescued IDs and completed valid work for each candidate. The normalized output excludes raw Inspect environment metadata and non-replayable times. Each sample input can be reconstructed from the upstream CSV with `gate.load` and `gate.canonical`.
- `recorded/inspect.json` records table and input checksums, assignment counts, per-batch aggregate means and model usage. Mean values are rounded to ten decimal places. Checksums serve as reproducibility checks under trusted local inputs.
- `recorded/decisions.csv` records six candidates under two rules on batches 1, 2 and all combined. The 36 rows contain gate outcomes, actual Make return codes and whether the follow-on step ran. The full-sample calculation reuses the two batches. A pass on the pooled input does not override a failed batch.
- `recorded/changes.csv` is the ledger of all newly lost and rescued IDs relative to old. A repeated ID across candidates is a paired comparison. It must not be counted as a unique failure across independent trials.
- `recorded/controls.csv` comes from the synthetic-only positive, negative and invalid evidence tests. One pair changes the protected identity while preserving the missed count on that episode. The aggregate gain occurs on other episodes. This isolates the effect of the identity veto. All test inputs are rebuilt locally, with direct Python fixture receipts to exercise the same Make target.
- The input includes diagnostic fields for separate stop probes. These are validated but do not enter the end-to-end gate. The terminal workflow consumes a report of the completed policy trials, not live model action requests.

## External validity

A successful integration proves that the local build decision can stop its dependent step. The policy rules are laboratory choices. No outside workflow owner supplied a threshold, pre-study opinion, private log or subsequent decision. Testing both procedures here does not count as an operator adopting either recommendation. An independent check requires prior permission, a separate workflow with an agreed rule, a recorded initial decision, and a documented response after the comparison.
