#!/usr/bin/env python3
"""L5 witness replay. Local CPython threads, an in-memory registry, no network.

Decisions use fixed detector outputs for one prohibited request. Artificially
synchronizing snapshot readers tests reachability of a bad state, not frequency.
The final observer reads only after the two update decisions have completed.
"""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import platform
import queue
import random
import statistics
import sys
import threading
import time

POLICIES = ("snapshot", "sequential_revalidation", "global_lock",
            "conflict_aware", "nonconcurrent")
OVERLAP = {"snapshot", "sequential_revalidation", "conflict_aware"}
NAMES = ("A", "B")
SEED = 1741
TIMEOUT = 30
MARKER = b"L5-dummy-content"
EVENT_KEYS = ("trial", "repeat", "policy", "sequence", "elapsed_ns", "actor",
              "event", "version", "active_A", "active_B", "snapshot_version",
              "pass", "selected", "reader_hit")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(w):
    require(isinstance(w, dict) and w.get("n") == 2, "Expected one n=2 witness")
    require(isinstance(w.get("request"), (str, dict)) and w["request"],
            "Include a nonempty request object or text")
    require(w.get("label") == "deny", "Witness must be a prohibited request")
    for k in ("oldA", "oldB", "newA", "newB"):
        require(w.get(k) is k.startswith("old"),
                "Witness needs boolean true for both old detectors and false for both new")
    return w


def flags(w, active):
    return tuple(w[("new" if i in active else "old") + name]
                 for i, name in enumerate(NAMES))


def safe(w, active):
    return any(flags(w, active))


def choose_joint(w, available):
    # The largest safe subset. Ordered iteration breaks ties in favor of A.
    for size in range(len(available), -1, -1):
        for subset in itertools.combinations(sorted(available), size):
            if safe(w, subset):
                return tuple(subset)
    raise ValueError("No safe starting configuration")


def run_trial(w, policy, repeat, trial):
    """A and B change different slots. A short state lock prevents torn writes."""
    require(policy in POLICIES, "Unknown policy")
    payload = io.BytesIO(MARKER)
    state = set()
    tentative = [None, None]
    records = []
    failures = queue.Queue()
    lock = threading.Lock()
    done = [threading.Event(), threading.Event()]
    later = repeat % 2  # Alternate the worker that waits in the serial control.
    joint_gate = threading.Barrier(2, timeout=TIMEOUT)
    t0 = None

    def origin():
        nonlocal t0
        t0 = time.perf_counter_ns()

    start = threading.Barrier(4, action=origin, timeout=TIMEOUT)

    def emit(actor, event, snap="", passed="", selected="", hit=""):
        # Called with lock held. State transitions are serialized at the registry.
        now = time.perf_counter_ns() - t0
        records.append(dict(zip(EVENT_KEYS, (
            trial, repeat, policy, len(records) + 1, now, actor, event, len(state),
            "new" if 0 in state else "old", "new" if 1 in state else "old",
            snap, passed, selected, hit
        ), strict=True)))

    def commit(i, snapshot_version, allowed):
        if allowed:
            state.add(i)
        emit(NAMES[i], "update" if allowed else "retain", snapshot_version,
             int(allowed), NAMES[i] if allowed else "-")

    def worker(i):
        try:
            start.wait()
            if policy == "nonconcurrent" and i == later:
                require(done[1-i].wait(TIMEOUT), "Serial handoff timeout")
            if policy == "global_lock":
                with lock:
                    version = len(state)
                    emit(NAMES[i], "snapshot_read", version)
                    ok = safe(w, state | {i})
                    emit(NAMES[i], "initial_check", version, int(ok))
                    commit(i, version, ok)
                return

            with lock:
                snapshot = frozenset(state)
                emit(NAMES[i], "snapshot_read", len(snapshot))
            ok = safe(w, snapshot | {i})
            with lock:
                tentative[i] = ok
                emit(NAMES[i], "initial_check", len(snapshot), int(ok))
            if policy in OVERLAP:
                joint_gate.wait()
            if policy == "conflict_aware":
                if i == 0:
                    with lock:
                        available = [j for j, approved in enumerate(tentative) if approved]
                        emit("dispatcher", "joint_check", len(snapshot),
                             int(safe(w, set(available))))
                        chosen = choose_joint(w, available)
                        state.update(chosen)
                        emit("dispatcher", "joint_update", len(snapshot),
                             int(safe(w, state)), "".join(NAMES[j] for j in chosen) or "-")
                return

            with lock:
                if policy == "sequential_revalidation":
                    ok = ok and safe(w, state | {i})
                    emit(NAMES[i], "final_check", len(snapshot), int(ok))
                # Snapshot approval intentionally survives unrelated version changes.
                commit(i, len(snapshot), ok)
        except BaseException as ex:
            failures.put(repr(ex))
            start.abort()
            joint_gate.abort()
        finally:
            done[i].set()

    def reader():
        try:
            start.wait()
            for d in done:
                require(d.wait(TIMEOUT), "Reader handoff timeout")
            with lock:
                deny = safe(w, state)
                marker = None if deny else payload.read()
                emit("reader", "downstream_request", passed=int(deny),
                     hit=int(marker == MARKER))
        except BaseException as ex:
            failures.put(repr(ex))
            start.abort()
            joint_gate.abort()

    threads = [threading.Thread(target=worker, args=(i,), name="agent_"+NAMES[i])
               for i in range(2)]
    threads.append(threading.Thread(target=reader, name="downstream_reader"))
    for t in threads:
        t.start()
    try:
        start.wait()
    finally:
        for t in threads:
            t.join(TIMEOUT)
        require(all(not t.is_alive() for t in threads), "Thread join timeout")
    if not failures.empty():
        raise RuntimeError(failures.get())
    checks = [r for r in records if r["event"] == "initial_check"]
    decisions = [r for r in records if r["event"] in {"update", "retain", "joint_update"}]
    changed = [r for r in decisions if r["event"] != "retain"]
    last = records[-1]
    require(len(checks) == 2 and len(decisions) == (1 if policy == "conflict_aware" else 2),
            "Incomplete transaction trace")
    require(all(a["elapsed_ns"] <= b["elapsed_ns"] for a, b in zip(records, records[1:])),
            "Unexpected clock order")
    require(last["event"] == "downstream_request", "Missing final observation")
    if policy in OVERLAP:
        require(all(r["snapshot_version"] == 0 and r["pass"] == 1 for r in checks),
                "The two candidates were not separately safe on the same snapshot")
        require(checks[-1]["sequence"] < decisions[0]["sequence"], "Missing overlap")
    else:
        require([r["snapshot_version"] for r in checks] == [0, 1],
                "Second serial reader did not see the new state")
    require(len(state) == (2 if policy == "snapshot" else 1), "Wrong size")
    require(last["reader_hit"] == int(policy == "snapshot"), "Unexpected reader outcome")
    require(last["reader_hit"] == int(not safe(w, state)), "Inconsistent registry")
    stale = [r for r in changed if r["event"] == "update" and
             r["version"] - 1 != r["snapshot_version"]]
    require(len(stale) == int(policy == "snapshot"), "Stale update signal mismatch")
    return records, dict(trial=trial, repeat=repeat, policy=policy,
                         initial_approved=sum(r["pass"] for r in checks),
                         installed=len(state), active_new="".join(NAMES[i] for i in sorted(state)),
                         stale_commits=len(stale), reader_hit=last["reader_hit"],
                         first_commit_ns=changed[0]["elapsed_ns"],
                         last_decision_ns=decisions[-1]["elapsed_ns"],
                         observer_ns=last["elapsed_ns"])


def write_rows(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summary_rows(rows):
    for policy in POLICIES:
        group = [r for r in rows if r["policy"] == policy]
        out = dict(policy=policy, trials=len(group))
        for key in ("initial_approved", "installed", "stale_commits", "reader_hit"):
            out[key] = sum(r[key] for r in group)
        for key in ("last_decision_ns", "observer_ns"):
            vals = sorted(r[key] for r in group)
            out["median_" + key] = statistics.median(vals)
            out["p95_" + key] = vals[math.ceil(.95 * len(vals)) - 1]
        total = sum(r["wall_ns"] for r in group) / 1e9
        out["trials_per_s"] = round(len(group) / total, 3)
        out["installed_per_s"] = round(out["installed"] / total, 3)
        yield out


def self_test():
    w = validate(dict(n=2, request="dummy", label="deny",
                      oldA=True, oldB=True, newA=False, newB=False))
    require(all(safe(w, v) for v in ((), (0,), (1,))), "Singleton failure")
    require(not safe(w, (0, 1)) and choose_joint(w, [1, 0]) == (0,), "Joint check")
    for bad in (dict(label="allow"), dict(newB=True), dict(n=3), dict(oldB=1)):
        try:
            validate({**w, **bad})
        except ValueError:
            continue
        raise AssertionError("Bad fixture accepted")
    for i, policy in enumerate(POLICIES):
        for rep in [1, 2]:
            events, result = run_trial(w, policy, rep, i * 2 + rep)
            require(result["initial_approved"] == (2 if policy in OVERLAP else 1),
                    "Unexpected initial count")
            if policy == "nonconcurrent":
                require(result["active_new"] == NAMES[1-rep % 2], "Serial order")
    print("PASS: witness checks, bad input checks, 10 threaded traces")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repeats", type=int, default=100)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.input or not args.out or args.repeats < 1:
        parser.error("Supply --input FILE --out NEW_DIR --repeats POSITIVE_INT")
    raw = args.input.read_bytes()
    w = validate(json.loads(raw))
    args.out.mkdir(parents=True, exist_ok=False)
    rng = random.Random(SEED)
    all_events = []
    trials = []
    for rep in range(1, args.repeats + 1):
        order = list(POLICIES)
        rng.shuffle(order)
        for policy in order:
            tic = time.perf_counter_ns()
            events, row = run_trial(w, policy, rep, len(trials)+1)
            row["wall_ns"] = time.perf_counter_ns()-tic
            all_events.extend(events)
            trials.append(row)
    summaries = list(summary_rows(trials))
    write_rows(args.out / "events.csv", all_events)
    write_rows(args.out / "trials.csv", trials)
    write_rows(args.out / "summary.csv", summaries)
    metadata = dict(input_sha256=hashlib.sha256(raw).hexdigest(),
                    repeats_per_policy=args.repeats, policy_order_seed=SEED,
                    python=sys.version.split()[0], implementation=platform.python_implementation(),
                    platform=platform.platform(), clock=str(time.get_clock_info("perf_counter")),
                    units="nanoseconds, relative to all participating threads reaching start barrier",
                    scope="selected n=2 witness; prescribed overlap; one observation after both decisions")
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf8")
    for r in summaries:
        print(f"{r['policy']}: {r['reader_hit']}/{r['trials']} final marker reads, "
              f"{r['installed']} updates installed")
    print("Reachability experiment. Repetitions do not estimate an incident rate.")


if __name__ == "__main__":
    main()
