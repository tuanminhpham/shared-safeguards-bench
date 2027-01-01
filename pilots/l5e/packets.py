"""Finite-frame packet queues for three fictional aggregate links.

No sockets, physical interfaces, optimization functions or other models are
used. See packets.md for the workload, tie orders and checks.
"""

from operator import index
from random import Random


def _counts(values, field, minimum=0):
    try:
        counts = tuple(index(x) for x in values)
    except TypeError as exc:
        raise ValueError(f"{field} requires integer counts") from exc
    if len(counts) != 3 or any(x < minimum for x in counts):
        raise ValueError(f"{field} requires three counts >= {minimum}")
    return counts


def _frame(queue, capacity):
    # All packets arrive at t=0. Serve one per slot, through t=capacity
    # inclusive. Entries are 0 for protected and 1 for extra traffic.
    delivered_p = delivered_x = expired_p = expired_x = 0
    for completion, extra in enumerate(queue, start=1):
        if completion <= capacity:
            if extra:
                delivered_x += 1
            else:
                delivered_p += 1
        elif extra:
            expired_x += 1
        else:
            expired_p += 1
    return delivered_p, delivered_x, expired_p, expired_x


def _link(capacity, p, x, mode, seed, frames):
    if mode == "shuffle":
        # One stream per link. Each packet index gets a rank in every
        # frame before the next packet draws its ranks. Appending extra
        # packets then preserves all earlier ranks in paired replays.
        rng = Random(seed)
        classes = [0] * p + [1] * x
        ranks = [rng.random() for _ in range(len(classes) * frames)]
    else:
        queue = [1] * x + [0] * p if mode == "fifo" else [0] * p + [1] * x

    late_p = late_x = 0
    for frame in range(frames):
        if mode == "shuffle":
            rank = ranks[frame::frames]
            order = sorted(range(len(classes)), key=rank.__getitem__)
            queue = [classes[i] for i in order]
        dp, dx, ep, ex = _frame(queue, capacity)
        # Independent checks only. Neither expression schedules packets.
        if dp + ep != p or dx + ex != x or dp + dx != min(capacity, p + x):
            raise AssertionError("packet conservation or work conservation failed")
        excess = max(0, p + x - capacity)
        if ep + ex != excess or not 0 <= ep <= min(p, excess):
            raise AssertionError("expiration bound failed")
        if mode == "fifo" and ep != min(p, excess):
            raise AssertionError("extra-first bound failed")
        if mode == "priority" and ep:
            raise AssertionError("protected priority bound failed")
        late_p += ep
        late_x += ex
    return late_p, late_x


def simulate(cap, protected, loads, mode="fifo", seed=0, frames=10):
    """Count offered packets and deadline misses (sent means offered).

    Input units are packets per frame. Each admitted request contributes
    one three-link load vector to every frame. All output counts span the
    full run. per_link counts protected misses in input link order.
    """
    if mode not in ("fifo", "shuffle", "priority"):
        raise ValueError("mode must be fifo, shuffle or priority")
    if not isinstance(frames, int) or isinstance(frames, bool) or frames < 1:
        raise ValueError("frames must be a positive integer")
    cap = _counts(cap, "cap", 1)
    protected = _counts(protected, "protected")
    if any(p > c for p, c in zip(protected, cap)):
        raise ValueError("protected demand alone exceeds capacity")
    extra = [0, 0, 0]
    for row in loads:
        for j, value in enumerate(_counts(row, "load")):
            extra[j] += value
    master = Random(index(seed)) if mode == "shuffle" else None
    per_link = []
    extra_late = 0
    for c, p, x in zip(cap, protected, extra):
        sub = master.getrandbits(128) if master is not None else 0
        ep, ex = _link(c, p, x, mode, sub, frames)
        per_link.append(ep)
        extra_late += ex
    return {
        "protected_sent": frames * sum(protected),
        "protected_late": sum(per_link),
        "extra_sent": frames * sum(extra),
        "extra_late": extra_late,
        "links_late": sum(n > 0 for n in per_link),
        "per_link": per_link,
    }
