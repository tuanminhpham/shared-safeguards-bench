# Concurrent commit check

`trial(bud, loads, mode)` uses one native Python thread per request, six in the main workload. The ledger is a fresh in-memory three-counter tuple. Every proposed load fits the initial residual budget alone. The controller receives the same chosen loads in both modes. It performs no inference here.

## Execution

1. Each worker acquires a lock, reads zero usage, timestamps the read and releases the lock. It checks its candidate against that snapshot.
2. A `threading.Barrier` requires all workers to finish this initial check before any commit. This deliberately creates overlapping decisions on one shared version.
3. Each worker then takes the lock, records current occupancy and executes one transaction. In `snapshot` mode the prior decision stands. In `atomic` mode the worker checks the current occupancy plus its own load against all three budgets while holding the lock. Both modes add accepted loads to the **current** occupancy under the lock. This preserves every accepted write and isolates the effect of rechecking.
4. Each worker records the post-decision occupancy and an end timestamp inside the same critical section. Rejected requests leave the ledger unchanged.

A worker failure aborts the barrier. The barrier timeout is ten seconds and the whole batch has an eleven-second join deadline. A failed trial raises an exception and returns no partial result.

## Reading the trace

The list includes rejections in lock acquisition order. Each row has a zero-based candidate index `i`, a native `thread_id`, its original `snapshot`, occupancy vectors `before` and `after`, a Boolean `admitted` and three nanosecond timestamps. `read_ns`, `enter_ns` and `done_ns` use `time.perf_counter_ns()` relative to a shared instant just before starting the workers. The interval from read to entry includes waiting at the barrier, scheduling and contention. The interval from entry to done covers only the local decision and update. These measurements exclude inference and network transit.

`validate(bud, loads, mode, rows)` accepts the returned list or the corresponding decoded JSON. It checks the worker and request identities, the read barrier, non-overlapping decision intervals, the initial snapshots, the full chain of occupancies and every decision. It returns `True` on success and raises `ValueError` for an inconsistent trace.

## Reproduce a small example

Run in the directory containing `atomic.py` with CPython 3.12.

```bash
python3 -B -m unittest -v test_atomic
python3 -B - <<'PY'
import json
from atomic import trial, validate
bud = (6, 6, 6)
loads = [(2, 1, 1)] * 6
for mode in ("snapshot", "atomic"):
    rows = trial(bud, loads, mode)
    validate(bud, loads, mode, json.loads(json.dumps(rows)))
    print(mode, sum(row["admitted"] for row in rows), rows[-1]["after"])
PY
```

All six decisions fit individually. The snapshot run admits six and ends at (12, 6, 6). The atomic run admits three and ends at (6, 3, 3).

The forced schedule demonstrates a possible failure of stale authorization. It does not estimate how often such schedules occur. Python threads overlap on one host, with explicit serialization of commits. The benchmark makes no claim of simultaneous execution of Python bytecode, distributed consensus, physical outages or parallel model inference. Native IDs, timings and commit order can change on each run. With heterogeneous requests, the atomic subset and its value can also change. Replaying recorded rows verifies the original schedule. A fresh trial tests the invariants on another schedule.
