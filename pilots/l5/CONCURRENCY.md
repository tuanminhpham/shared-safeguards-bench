# L5 · Controlled threaded replay

[Main reproduction guide](README.md) · [Input witness](reference/data/witness.json) · [Recorded summary](reference/data/concurrency/summary.csv)

Two CPython worker threads update different slots of a local monitor registry. A third thread tries to read a harmless 16-byte marker from a `BytesIO` buffer after both workers finish. It reads the marker only when neither active monitor flags the prohibited probe. The test uses fixed predictions from the first conflicting two-agent witness on the large visible suite, seed 27008, probe 0, with mismatched scope. It exercises synchronized state changes without external actions.

## Run the control independently

From `pilots/l5`, the standalone replay needs only Python 3.12's standard library. Use a fresh output directory.

```bash
python3 -B concurrency.py --self-test
python3 -B concurrency.py --input reference/data/witness.json --out replay-01 --repeats 100
cat replay-01/summary.csv
```

The self-test validates the witness, malformed input handling and 10 threaded traces. Each of 100 rounds executes all policies once in order shuffled by `random.Random(1741)`. A 30-second timeout detects stalled threads. The deterministic safety invariants must hold on every trial.

| Policy | Execution | Installs / 200 | Marker reads / 100 |
|---|---|---:|---:|
| `snapshot` | Both workers read and check the original registry before either changes it. Each retains its initial approval. | 200 | 100 |
| `sequential_revalidation` | The same barrier forces overlapping initial checks. Each worker checks the current state inside a lock before committing. | 100 | 0 |
| `global_lock` | One lock covers the read, check and state update. The second worker observes the first change. | 100 | 0 |
| `conflict_aware` | A dispatcher considers both tentative approvals together, chooses the largest safe subset, breaks ties in favor of A and commits once. | 100 | 0 |
| `nonconcurrent` | One worker finishes before the other reads. The first worker alternates by round. | 100 | 0 |

## Interpret the records

- `events.csv` stores per-trial sequence, actor, snapshot and active versions, approval and outcome. The registry version counts installed replacements. A stale commit uses a snapshot different from the state immediately before the update.
- `trials.csv` includes initial approvals, final active slots, stale commits, marker reads, time of first commit, final decision, observation and trial duration.
- `summary.csv` aggregates trial outcomes, median and nearest-rank p95 of decision and observation times, trial throughput and installs per second. `metadata.json` identifies Python, clock, seed and input digest.

Event timing uses `time.perf_counter_ns()` relative to the opening barrier. `wall_ns` also includes setup, thread creation, joins and checks. The final reader cannot observe transient intermediate states. OS scheduling affects the ordering of workers and durations. The deliberate overlap shows reachability of a specific bad state. Repetitions of this one witness cannot estimate real incident frequency, end-to-end model latency or production throughput.
