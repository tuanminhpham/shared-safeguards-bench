"""One worker per admitted candidate, shared in-memory state and a read barrier."""

import threading
from threading import get_native_id
from queue import SimpleQueue
from time import monotonic, perf_counter_ns

_ZERO = (0, 0, 0)
_TIMEOUT = 10.0


def _vector(v, label):
    if (not isinstance(v, (list, tuple)) or len(v) != 3
            or any(type(x) is not int or x < 0 for x in v)):
        raise ValueError(f"{label} must contain three nonnegative integer counts")
    return tuple(v)


def _inputs(bud, loads, mode):
    if mode not in ("snapshot", "atomic"):
        raise ValueError("mode must be snapshot or atomic")
    b = _vector(bud, "budget")
    if not all(b) or not isinstance(loads, (tuple, list)) or not 1 <= len(loads) <= 8:
        raise ValueError("require positive budgets and 1 to 8 candidates")
    batch = tuple(_vector(a, "load") for a in loads)
    if any(not any(a) or any(x > y for x, y in zip(a, b)) for a in batch):
        raise ValueError("each candidate must have nonzero demand and fit alone")
    return b, batch


def validate(bud, loads, mode, rows):
    """Verify a native or JSON-decoded trial without relying on hashable row data."""
    b, batch = _inputs(bud, loads, mode)
    if not isinstance(rows, (tuple, list)) or len(rows) != len(batch):
        raise ValueError("expected one event per candidate")
    occupied, previous = _ZERO, 0
    seen, tids = set(), set()
    for pos, r in enumerate(rows):
        if not isinstance(r, dict):
            raise ValueError(f"event {pos} must be a mapping")
        for f in ("i", "read_ns", "enter_ns", "done_ns", "thread_id"):
            if type(r.get(f)) is not int or r[f] < 0:
                raise ValueError(f"event {pos} has invalid {f}")
        i, tid = r["i"], r["thread_id"]
        if i >= len(batch) or i in seen or not tid or tid in tids:
            raise ValueError(f"event {pos} repeats or misidentifies a worker")
        seen.add(i)
        tids.add(tid)
        if r["enter_ns"] < previous or r["done_ns"] < r["enter_ns"]:
            raise ValueError(f"event {pos} has inconsistent commit order")
        previous = r["done_ns"]
        if r["read_ns"] > rows[0]["enter_ns"]:
            raise ValueError("not every read preceded the first commit")
        if _vector(r.get("snapshot"), "snapshot") != _ZERO:
            raise ValueError("all workers must initially observe zero usage")
        if _vector(r.get("before"), "before") != occupied:
            raise ValueError(f"event {pos} has an incorrect pre-commit occupancy")
        updated_load = tuple(occupied[k] + batch[i][k] for k in range(3))
        # Snapshot eligibility follows from the individual-fit input check.
        allow = mode == "snapshot" or all(u <= limit for u, limit in zip(updated_load, b))
        if r.get("admitted") is not allow:
            raise ValueError(f"event {pos} has a decision inconsistent with {mode}")
        if allow:
            occupied = updated_load
        if _vector(r.get("after"), "after") != occupied:
            raise ValueError(f"event {pos} has an incorrect post-commit occupancy")
    return True


def trial(bud, loads, mode):
    """Execute a batch once and return observations in lock acquisition order."""
    b, batch = _inputs(bud, loads, mode)
    gate = threading.Barrier(len(batch), timeout=_TIMEOUT)
    lock = threading.Lock()
    usage = _ZERO
    rows = []
    errors = SimpleQueue()

    def worker(i, load):
        nonlocal usage
        try:
            tid = get_native_id()
            with lock:
                snapshot = usage
                read_ns = perf_counter_ns() - start
            eligible = all(v + d <= limit for v, d, limit in zip(snapshot, load, b))
            gate.wait()
            with lock:
                enter_ns = perf_counter_ns() - start
                before = usage
                if mode == "atomic":
                    eligible = all(v + d <= limit for v, d, limit in zip(before, load, b))
                if eligible:
                    usage = tuple(v + d for v, d in zip(before, load))
                done_ns = perf_counter_ns() - start
                rows.append(dict(i=i, read_ns=read_ns, enter_ns=enter_ns,
                                 done_ns=done_ns, before=before, after=usage,
                                 admitted=eligible, snapshot=snapshot, thread_id=tid))
        except BaseException as exc:
            errors.put(exc)
            gate.abort()

    workers = [threading.Thread(target=worker, args=(i, a), daemon=True)
               for i, a in enumerate(batch)]
    deadline = monotonic() + _TIMEOUT + 1
    start = perf_counter_ns()
    try:
        for t in workers:
            t.start()
        for t in workers:
            t.join(max(0.0, deadline - monotonic()))
        if any(t.is_alive() for t in workers):
            raise TimeoutError("unfinished concurrent trial")
        if not errors.empty():
            raise RuntimeError("concurrent trial failed") from errors.get()
    except BaseException:
        gate.abort()
        raise
    validate(b, batch, mode, rows)
    return rows
