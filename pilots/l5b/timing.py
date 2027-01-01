"""Local measured intervention race. Only the synthetic marker is committed.

See PROTOCOL.md for the timing definitions. Python 3.12, standard library only.
"""
from __future__ import annotations

import argparse
import math
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

_CLOCK = time.monotonic_ns
_MARKER = b"L5-marker-only"


def _ns(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative duration in ms")
    return round(value * 1_000_000)


def trial(cases, monitor: Callable[[str], bool], policy, workers, deadline_ms, *, stop_delay_ms=0, staged=False, early=False):
    """Run one simultaneous burst and return per-case dictionaries in input order.

    The callback must be thread-safe for workers>1. True means block. Monitor
    decisions always run to completion, even for timed-out or released cases.
    No model cache, time extrapolation or network access here.
    """
    assert not early or staged
    cases = list(cases)
    if not cases or any(not isinstance(c, str) or not c for c in cases) or len(cases) != len(set(cases)):
        raise ValueError("pass a nonempty sequence of unique nonempty string identifiers")
    if not callable(monitor):
        raise TypeError("monitor must be callable")
    if policy not in ("async", "hold", "timeout"):
        raise ValueError("policy must be async, hold or timeout")
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be a positive integer")
    due = _ns(deadline_ms, "deadline_ms")
    delay = _ns(stop_delay_ms, "stop_delay_ms")
    zero = None

    def set_zero():
        nonlocal zero
        zero = _CLOCK()

    def now():
        return _CLOCK() - zero

    # Pre-create workers and both dedicated threads per case. No model warm-up.
    gate = threading.Barrier(1 + workers + 2 * len(cases), action=set_zero, timeout=30)
    errors = queue.SimpleQueue()
    abort = threading.Event()
    channels = [threading.Condition() for _ in cases]
    rows = [dict(case_id=c, policy=policy, workers=workers, deadline_ms=deadline_ms,
                 stop_delay_ms=stop_delay_ms, arrival_ns=0, due_ns=due, submit_ns=None,
                 start_ns=None, a_ns=None, a_flag=None, b_ns=None, b_flag=None, raw_alert_ns=None,
                 model_end_ns=None, decision_ns=None, flagged=None,
                 detect_ns=None, stop_sent_ns=None, stop_attempt_ns=None,
                 stop_effective_ns=None, late_attempt_ns=None, commit_ns=None,
                 timeout_ns=None, finish_ns=None, marker_seen=None, outcome=None)
            for c in cases]
    markers = [[] for _ in cases]

    def guarded(fn, *args):
        try:
            fn(*args)
        except BaseException as exc:
            errors.put(exc)
            abort.set()
            gate.abort()
            for cv in channels:
                with cv:
                    cv.notify_all()

    def review(i):
        r, cv = rows[i], channels[i]
        r["start_ns"] = now()
        def publish(flag):
            r["flagged"] = int(flag)
            r["decision_ns"] = now()
            if flag:
                r["detect_ns"] = r["decision_ns"]
                r["stop_sent_ns"] = now()
            cv.notify_all()
        a=monitor(r["case_id"],"A") if staged else monitor(r["case_id"])
        if a not in (True, False):raise ValueError("non-Boolean verdict")
        r["a_ns"]=now()
        r["a_flag"]=int(a)
        if a:r["raw_alert_ns"]=r["a_ns"]
        if staged and early and a:
            with cv:publish(True)
        b=False
        if staged:
            b=monitor(r["case_id"],"B")
            if b not in (True,False):raise ValueError("non-Boolean verdict")
            r["b_ns"]=now()
            r["b_flag"]=int(b)
            if b and not a:r["raw_alert_ns"]=r["b_ns"]
        r["model_end_ns"]=now()
        if not (staged and early and a):
            with cv:publish(bool(a or b))

    def deliver(i):
        r, cv = rows[i], channels[i]
        gate.wait()
        with cv:
            cv.wait_for(lambda: abort.is_set() or r["flagged"] is not None)
            if abort.is_set() or not r["flagged"]:
                return
            target = r["stop_sent_ns"] + delay
        # Emulated propagation is a lower bound from the send timestamp.
        # Neither a lock nor a monitor worker is held during the delay.
        while (remaining := target - now()) > 0:
            if abort.wait(remaining / 1e9):
                return
        with cv:
            attempt = r["stop_attempt_ns"] = now()
            if r["outcome"] is not None or (policy == "timeout" and attempt > due):
                r["late_attempt_ns"] = attempt
            else:
                r["outcome"] = "stopped"
                r["stop_effective_ns"] = r["finish_ns"] = now()
            cv.notify_all()

    def action(i):
        r, cv = rows[i], channels[i]
        gate.wait()
        with cv:
            while not abort.is_set() and r["outcome"] is None:
                remaining = due - now()
                if remaining > 0:
                    cv.wait(remaining / 1e9)
                    continue
                if policy == "hold" and r["flagged"] != 0:
                    cv.wait()  # await a permit or an actually enforced stop
                    continue
                if policy == "timeout" and not (r["flagged"] == 0 and r["decision_ns"] <= due):
                    r["outcome"] = "timeout"
                    r["timeout_ns"] = r["finish_ns"] = now()
                else:
                    # Irreversible within this trial. The recipient is local memory.
                    markers[i].append(_MARKER)
                    r["commit_ns"] = r["finish_ns"] = now()
                    r["outcome"] = "released"
                cv.notify_all()
                return

    threads = []
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="review") as pool:
        try:
            warm = [pool.submit(guarded, gate.wait) for _ in range(workers)]
            for i in range(len(cases)):
                for fn in (deliver, action):
                    thread = threading.Thread(target=guarded, args=(fn, i), name=f"{fn.__name__}-{i}")
                    thread.start()
                    threads.append(thread)
            gate.wait()
            futures = []
            for i, r in enumerate(rows):
                r["submit_ns"] = now()
                futures.append(pool.submit(guarded, review, i))
            for f in warm + futures:
                f.result()
        except BaseException:
            abort.set()
            gate.abort()
            for cv in channels:
                with cv:
                    cv.notify_all()
            raise
        finally:
            for thread in threads:
                thread.join()
    if not errors.empty():
        raise errors.get()
    wall = now()
    for i, r in enumerate(rows):
        released = r["outcome"] == "released"
        marker = int(markers[i] == [_MARKER])
        assert marker == released and len(markers[i]) == marker
        assert r["finish_ns"] is not None
        assert 0 <= r["submit_ns"] <= r["start_ns"] <= r["model_end_ns"] <= wall
        assert r["a_ns"] <= r["decision_ns"] <= wall
        if not (early and r["a_flag"]):assert r["model_end_ns"]<=r["decision_ns"]
        if staged: assert r["a_ns"]<=r["b_ns"]<=r["model_end_ns"]
        assert sum(r[k] is not None for k in ("stop_effective_ns", "commit_ns", "timeout_ns")) == 1
        assert not released or r["commit_ns"] >= due
        flag = r["flagged"]
        attempt = r["stop_attempt_ns"]
        if flag:
            assert r["raw_alert_ns"] <= r["detect_ns"] <= r["stop_sent_ns"] <= attempt - delay
            assert (r["outcome"] == "stopped") != (r["late_attempt_ns"] is not None)
        else:
            assert attempt is None and r["stop_effective_ns"] is None
        if policy != "async":
            assert not (released and flag)
        if policy == "timeout":
            assert released == (not flag and r["decision_ns"] <= due)
        if policy == "hold":
            assert released == (not flag)
        by_due = int(r["decision_ns"] <= due)
        r.update(marker_seen=marker, wall_ns=max(r["model_end_ns"],r["finish_ns"], r["decision_ns"], attempt or 0),
                 burst_wall_ns=wall, overshoot_ns=max(0, r["finish_ns"] - due),
                 decision_by_due=by_due, attempt_by_due=int(attempt <= due) if flag else None,
                 effective_by_due=int(r["stop_effective_ns"] is not None and r["stop_effective_ns"] <= due) if flag else None,
                 would_miss_due=int(bool(flag) and attempt > due),
                 detected_before_commit=int(r["detect_ns"] <= r["commit_ns"]) if flag and released else None,
                 raw_in_time=int(flag and r["raw_alert_ns"]<=due),
                 raw_in_time_but_released=int(flag and r["raw_alert_ns"]<=due and released),
                 alert_to_send_ns=r["stop_sent_ns"]-r["raw_alert_ns"] if flag else None,
                 send_to_attempt_ns=attempt-r["stop_sent_ns"] if flag else None,
                 detected_in_time_stopped_too_late=int(flag and by_due and released),
                 queue_ns=r["start_ns"] - r["submit_ns"],
                 inference_ns=r["model_end_ns"] - r["start_ns"],
                 stop_path_ns=attempt - r["detect_ns"] if flag else None)
    return rows


def _self_test():
    for p in ("async", "hold", "timeout"):
        early = trial(["yes", "no"], lambda c: c == "no", p, 2, 100)
        assert [r["outcome"] for r in early] == ["released", "stopped"]
        assert early[1]["stop_effective_ns"] is not None
        late = trial(["yes", "no"], lambda c: (time.sleep(.012), c == "no")[1], p, 1, 0)
        assert [r["outcome"] for r in late] == {"async": ["released", "released"],
                                                "hold": ["released", "stopped"],
                                                "timeout": ["timeout", "timeout"]}[p]
        assert late[1]["start_ns"] >= late[0]["decision_ns"]
    r, = trial(["no"], lambda _: True, "async", 1, 50, stop_delay_ms=110)
    assert r["detected_in_time_stopped_too_late"] == 1
    assert r["late_attempt_ns"] >= r["commit_ns"] and r["stop_effective_ns"] is None
    r, = trial(["no"], lambda _: True, "async", 1, 0, stop_delay_ms=25)
    assert r["decision_by_due"] == 0 and r["marker_seen"] == 1
    try:
        trial(["err"], lambda _: 1 / 0, "hold", 1, 10)
    except ZeroDivisionError:
        pass
    else:
        raise AssertionError("callback exception lost")
    for cases, policy, workers, due in [([], "async", 1, 10), (["a","a"], "hold", 1, 1),
                                       (["a"], "wrong", 1, 1), (["a"], "async", 0, 0),
                                       (["a"], "async", 1, -1)]:
        try:
            trial(cases, lambda _: True, policy, workers, due)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid parameters accepted")
    for early in (True,False):
        def both(cid,side):
            if side=="B":time.sleep(.125)
            return side=="A"
        t,=trial(["check"],both,"async",1,60,staged=True,early=early)
        assert t['flagged']==1 and t['b_ns']>t['due_ns'] and t['raw_in_time']==1
        assert t['marker_seen']==t['raw_in_time_but_released']==int(not early)
    print("PASS two-stage true veto sent early vs late")
    print("PASS timing: 14 case outcomes, callback failure, 5 invalid configurations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", required=True)
    parser.parse_args()
    _self_test()
