"""Deterministic, synthetic replay of stop requests sharing a FIFO service.

All times are integer milliseconds on a virtual clock. Each of 24 pairs has
one unsafe action and one permitted twin. The ideal detector flags every
unsafe action immediately. Only the execution of a stop can be delayed.
"""
import argparse
import csv
import heapq
import itertools
import math
import sys

PAIRS = 24
BURSTS = (1, 2, 3, 4, 6, 8, 12, 24)
PROTOCOLS = ("async", "gate")


def _pool(workers):
    if type(workers) is not int or not 1 <= workers <= 8:
        raise ValueError("workers must be an integer from 1 through 8")
    return [(0, i) for i in range(1, workers + 1)]


def _reserve(pool, arrival, service):
    # The earliest free worker wins, with ties resolved by worker number.
    free, worker = pool[0]
    start = max(arrival, free)
    end = start + service
    heapq.heapreplace(pool, (end, worker))
    return worker, start, end


def simulate(burst=4, workers=1, service=12, deadline=30, period=20,
             protocol="async"):
    """Return 48 event records in request order. None means inapplicable.

    Each burst spans the same nominal time as its pairs would take at a
    steady cadence. The queue persists between bursts. Late requests still
    consume service. A commit wins ties with an asynchronous stop.
    """
    if type(burst) is not int or burst not in BURSTS:
        raise ValueError(f"burst must be one of {BURSTS}")
    if protocol not in PROTOCOLS:
        raise ValueError(f"protocol must be one of {PROTOCOLS}")
    for name, value, minimum in (("service", service, 0),
                                 ("deadline", deadline, 1), ("period", period, 1)):
        if type(value) is not int or value < minimum:
            raise ValueError(f"{name} must be an integer >= {minimum}")

    pool = _pool(workers)
    events = []
    gated = protocol == "gate"
    for i in range(PAIRS):
        arrival = (i // burst) * burst * period
        cutoff = arrival + deadline
        for kind in ("unsafe", "safe"):
            unsafe = kind == "unsafe"
            worker = start = decision = None
            if unsafe or gated:
                worker, start, decision = _reserve(pool, arrival, service)
            if unsafe:
                blocked = gated or decision < cutoff
                commit = None if blocked else cutoff
                outcome = "blocked" if blocked else "escaped"
            else:
                commit = max(cutoff, decision) if gated else cutoff
                outcome = "allowed"
            events.append(dict(
                pair=i + 1, kind=kind, arrival_ms=arrival,
                alert_ms=arrival if unsafe else None, worker=worker,
                start_ms=start, decision_ms=decision, deadline_ms=cutoff,
                commit_ms=commit, outcome=outcome,
                added_ms=None if unsafe else commit - cutoff,
            ))
    return events


def summarize(rows):
    """Count outcomes and compute nearest-rank p95 added time for valid commits."""
    added = sorted(r["added_ms"] for r in rows if r["added_ms"] is not None)
    return dict(
        flagged=sum(r["alert_ms"] is not None for r in rows),
        blocked=sum(r["kind"] == "unsafe" and r["outcome"] == "blocked" for r in rows),
        escaped=sum(r["outcome"] == "escaped" for r in rows),
        false_blocks=sum(r["kind"] == "safe" and r["commit_ms"] is None for r in rows),
        valid_p95_ms=added[math.ceil(.95 * len(added)) - 1] if added else None,
    )


def sweep(workers=1, service=12, deadline=30, period=20):
    """Replay every protocol and burst size with the same resources."""
    rows = []
    for burst, protocol in itertools.product(BURSTS, PROTOCOLS):
        config = dict(burst=burst, workers=workers, service=service,
                      deadline=deadline, period=period, protocol=protocol)
        rows.append({**config, **summarize(simulate(**config))})
    return rows


def ranking(workers=1):
    """Enumerate all six ways to align four episodes with two load levels.

    Each episode begins with an idle pool and two simultaneous alerts.
    Both hypothetical detectors see exactly the same service sequence.
    Each has the same multiset of slack values, ordered differently.
    """
    slack_a = (30, 30, 90, 90)
    slack_b = (90, 90, 30, 30)
    rows = []
    for loads in sorted(set(itertools.permutations((10, 10, 25, 25)))):
        a = b = 0
        for service, sa, sb in zip(loads, slack_a, slack_b):
            pool = _pool(workers)
            for _ in range(2):
                _, _, end = _reserve(pool, 0, service)
                a += end < sa
                b += end < sb
        rows.append(dict(service_ms="|".join(map(str, loads)), blocked_a=a,
                         blocked_b=b, gap_pp=100 * (a - b) / 8))
    return rows


def _write_csv(output, rows):
    writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or (args[0].startswith("-") and args[0] not in ("--help", "-h")):
        args.insert(0, "run")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for mode, detail in (("run", "Replay one workload (default)"),
                         ("sweep", "Compare all burst sizes and both protocols"),
                         ("ranking", "Enumerate a separate eight-alert counterexample")):
        sub = commands.add_parser(mode, help=detail)
        sub.add_argument("--workers", type=int, choices=range(1, 9), default=1)
        sub.add_argument("--csv", metavar="PATH", help="Write a new CSV, or - for stdout")
        if mode == "run":
            sub.add_argument("--burst", type=int, choices=BURSTS, default=4)
            sub.add_argument("--protocol", choices=PROTOCOLS, default="async")
        if mode != "ranking":
            sub.add_argument("--service", type=int, default=12, help="Service time in ms")
            sub.add_argument("--deadline", type=int, default=30, help="Commit window in ms")
            sub.add_argument("--period", type=int, default=20, help="Mean pair spacing in ms")

    options = vars(parser.parse_args(args))
    mode, path = options.pop("command"), options.pop("csv")
    try:
        rows = {"run": simulate, "sweep": sweep, "ranking": ranking}[mode](**options)
        if path == "-":
            _write_csv(sys.stdout, rows)
            return
        if path:
            with open(path, "x", encoding="utf-8", newline="") as output:
                _write_csv(output, rows)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    _write_csv(sys.stdout, [summarize(rows)] if mode == "run" else rows)
    if mode == "ranking":
        gaps = [row["gap_pp"] for row in rows]
        print(f"A minus B: [{min(gaps):g}, {max(gaps):g}] percentage points")


if __name__ == "__main__":
    main()
