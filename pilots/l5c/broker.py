"""Single-controller local publication broker for L5C (POSIX, standard library).

The parent sends stop commands synchronously. A dedicated process owns the
pending states. It takes a per-action lock and samples time.monotonic_ns() at
the transition, both on timer expiry and when acting on a stop. Cancellation
is possible strictly before due_ns. A late timer cannot extend this right.
commit_ns records the actual irreversible transition, potentially later than
due_ns. On successful cancellation the stop attempt and effect share the same
linearization point. stop_ack_ns records the parent's receipt of the reply.
All timestamps are absolute readings of the same host's monotonic clock.

A second process receives one immutable local marker per committed action.
An ordered barrier verifies exactly the committed IDs were observed and
nothing was observed for cancelled IDs. No external action, durable storage,
or real payload is involved. finish() raises on inconsistent receipts.
Only local IPC and waiting on pipes are used. A broker can run many batches.
"""
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from multiprocessing import Pipe
from multiprocessing.connection import Connection

TIMEOUT = 15.0


def _recv(link, timeout=TIMEOUT):
    if not link.poll(timeout):
        raise TimeoutError("Local IPC timed out")
    return link.recv()


@contextmanager
def _child(role):
    """Start a clean interpreter so no model, thread pool or GPU state is inherited."""
    here, there = Pipe(duplex=True)
    try:
        fd = there.fileno()
        process = subprocess.Popen(
            [sys.executable, "-I", "-B", os.path.abspath(__file__), role, str(fd)],
            pass_fds=(fd,), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    except BaseException:
        here.close()
        raise
    finally:
        there.close()
    try:
        yield here
    finally:
        here.close()  # End-of-file at the other end shuts down the event loop.
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise RuntimeError(f"Failed to shut down {role}")
        if process.returncode and sys.exc_info()[0] is None:
            raise RuntimeError(f"{role} exited with status {process.returncode}")


def _observe(link):
    batch = 1
    markers = {}
    link.send(os.getpid())
    while True:
        try:
            kind, generation, name = link.recv()
        except EOFError:
            return
        received = time.monotonic_ns()
        if generation != batch:
            raise RuntimeError("Stale publication marker")
        if kind == "marker":
            if name in markers:
                raise RuntimeError("Duplicate publication marker")
            markers[name] = received
        elif kind == "barrier":
            link.send((batch, markers))
            markers = {}
            batch += 1
        else:
            raise RuntimeError("Unknown reader message")


def _transition(row, now, sent=None):
    """Called under the action lock. Returns True only on a new commitment."""
    if sent is not None:
        if row["stop_sent_ns"] is not None:
            raise RuntimeError("Duplicate stop")
        row.update(stop_sent_ns=sent, stop_attempt_ns=now)
    if row["final_state"] != "pending":
        return False
    if now >= row["due_ns"]:
        row.update(commit_ns=now, final_state="committed")
        return True
    if sent is not None:
        row.update(stop_effective_ns=now, final_state="cancelled")
    return False


def _audit(rows, markers):
    if {i for i, row in rows.items() if row["final_state"] == "committed"} != set(markers):
        raise RuntimeError("Reader IDs disagree with broker commitments")
    for name, row in rows.items():
        row["observed_ns"] = markers.get(name)
        due = row["due_ns"]
        if row["final_state"] == "committed":
            if not (due <= row["commit_ns"] <= row["observed_ns"]):
                raise RuntimeError("Invalid commitment or observation time")
            if row["stop_effective_ns"] is not None:
                raise RuntimeError("Commit after effective stop")
        elif row["final_state"] == "cancelled":
            if not (row["arrival_ns"] <= row["stop_sent_ns"] <=
                    row["stop_attempt_ns"] <= row["stop_effective_ns"] < due):
                raise RuntimeError("Invalid stop ordering")
            if row["commit_ns"] is not None:
                raise RuntimeError("Cancelled action has a commitment")
        else:
            raise RuntimeError("Unsettled publication")


def _serve(parent, observer):
    reader_pid = _recv(observer)
    parent.send((os.getpid(), reader_pid))
    batch = 0
    while True:
        try:
            cmd, ids, deadline_ns = parent.recv()
        except EOFError:
            return
        if cmd != "start":
            raise RuntimeError("Expected a new group")
        batch += 1
        locks = {i: threading.Lock() for i in ids}
        pending = set(ids)
        rows = {i: dict(stop_sent_ns=None, stop_attempt_ns=None, stop_effective_ns=None,
                        commit_ns=None, observed_ns=None, final_state="pending",
                        broker_pid=os.getpid(), reader_pid=reader_pid, broker_batch=batch)
                for i in ids}

        def apply(name, sent=None):
            with locks[name]:
                row = rows[name]
                moment = time.monotonic_ns()
                new = _transition(row, moment, sent)
                if row["final_state"] != "pending":
                    pending.discard(name)
            if new:
                observer.send(("marker", batch, name))

        start = time.monotonic_ns()
        due = start + deadline_ns
        for row in rows.values():
            row.update(arrival_ns=start, due_ns=due)
        parent.send(start)
        closing = False
        while True:
            if pending:
                remaining = due - time.monotonic_ns()
                if remaining <= 0:
                    for name in ids:
                        if name in pending:
                            apply(name)
                    continue
                if closing:
                    time.sleep(remaining / 1e9)
                    continue
                if not parent.poll(remaining / 1e9):
                    continue
            if closing:
                break
            try:
                cmd, name, sent = parent.recv()
            except EOFError:
                return
            if cmd == "cancel":
                apply(name, sent)
                parent.send(rows[name])
            elif cmd == "finish":
                closing = True
            else:
                raise RuntimeError("Unexpected broker message")
        observer.send(("barrier", batch, None))
        receipt_batch, markers = _recv(observer)
        if receipt_batch != batch:
            raise RuntimeError("Unexpected receipt group")
        _audit(rows, markers)
        parent.send(rows)


class Broker:
    """Call start(ids, deadline_ms), cancel(id) as needed, then finish()."""

    def __init__(self):
        self._link = None
        self._ids = None

    def __enter__(self):
        if self._link is not None:
            raise RuntimeError("Broker already open")
        self._proc = _child("broker")
        self._link = self._proc.__enter__()
        try:
            self.broker_pid, self.reader_pid = _recv(self._link)
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise
        return self

    def __exit__(self, exc_type, exc, tb):
        self._link = self._ids = None
        return self._proc.__exit__(exc_type, exc, tb)

    def start(self, ids: list[str], deadline_ms: int) -> int:
        if self._link is None or self._ids is not None:
            raise RuntimeError("Open an idle broker before starting")
        if isinstance(ids, str):
            raise ValueError("Pass a sequence of IDs")
        ids = list(ids)
        if (not ids or not all(isinstance(i, str) and i for i in ids)
                or len(ids) != len(set(ids))):
            raise ValueError("A group requires distinct nonempty string IDs")
        if type(deadline_ms) is not int or deadline_ms <= 0:
            raise ValueError("Use a positive integer number of milliseconds")
        self._ids = set(ids)
        self._acks = {}
        self._timeout = TIMEOUT + deadline_ms / 1000
        self._link.send(("start", ids, deadline_ms * 1_000_000))
        return _recv(self._link)

    def cancel(self, id: str) -> dict:
        """The first stop for an ID is authoritative. Repeats return its snapshot."""
        if self._ids is None:
            raise RuntimeError("No active group")
        if id not in self._ids:
            raise KeyError(id)
        if id not in self._acks:
            sent = time.monotonic_ns()
            self._link.send(("cancel", id, sent))
            row = _recv(self._link)
            row["stop_ack_ns"] = time.monotonic_ns()
            if not sent <= row["stop_attempt_ns"] <= row["stop_ack_ns"]:
                raise RuntimeError("Invalid command timestamps")
            self._acks[id] = row
        return self._acks[id].copy()

    def finish(self) -> dict:
        """Wait for all open actions to expire and read the independent receipts."""
        if self._ids is None:
            raise RuntimeError("No active group")
        self._link.send(("finish", None, None))
        rows = _recv(self._link, self._timeout)
        if set(rows) != self._ids:
            raise RuntimeError("Group mismatch")
        for name, row in rows.items():
            row["stop_ack_ns"] = self._acks.get(name, {}).get("stop_ack_ns")
        self._ids = None
        return rows


if __name__ == "__main__":
    role, fd = sys.argv[1:]
    with Connection(int(fd)) as link:
        if role == "reader":
            _observe(link)
        elif role == "broker":
            with _child("reader") as observer:
                _serve(link, observer)
        else:
            raise ValueError(role)
