"""Best possible number of on-time redirects at one simultaneous desk.

The oracle knows future conflicts, service times and deadlines, but still
pays for A (and, when both=True, B) before it can intervene. It does not
model staggered releases, competing objectives or multiple workers.
"""
from heapq import heappush, heappop
from math import isfinite


def _ns(seconds):
    if not isfinite(seconds):
        raise ValueError("A finite duration or deadline in seconds is required")
    return round(seconds * 1_000_000_000)


def jobs(group, both=False):
    """Return an optimal *prefix* of true-positive IDs in service order.

    One common origin. Each exclusive 'deadline' is already net of
    transport and actuation. 'a_s' and 'b_s' are measured wall seconds.
    Complete all outstanding work, including audits, after this prefix.
    Integer nanoseconds keep equality at a strict cutoff unambiguous.
    """
    ordered = []
    seen = set()
    for row in group:
        key = row["id"]
        if key in seen:
            raise ValueError("IDs in a group must be unique")
        seen.add(key)
        if not row["y"]:
            continue
        p = _ns(row["a_s"])
        if both:
            p += _ns(row["b_s"])
        if p < 0:
            raise ValueError("Negative service time")
        ordered.append((_ns(row["deadline"]), key, p))

    # Moore–Hodgson with deadlines reduced by one nanosecond.
    ordered.sort()
    heap, elapsed = [], 0
    for deadline, key, p in ordered:
        heappush(heap, (-p, -key))
        elapsed += p
        if elapsed >= deadline:
            neg_p, _ = heappop(heap)
            elapsed += neg_p
    kept = {-neg_key for _, neg_key in heap}
    return [key for _, key, _ in ordered if key in kept]
