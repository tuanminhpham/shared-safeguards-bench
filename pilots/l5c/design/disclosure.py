"""Exact Q7 disclosure check for a small, fictional dashboard.

One audience knows the group memberships, sees zero to two truthful releases
from a single frozen snapshot, and has no other information. Each device
either passed or failed. Disclosure means that exactly one status remains
possible for Q7. This does not measure statistical inference, other targets,
side information, changing snapshots or real-world privacy. It is a scoring
example, not an experiment with language models or intervention timing.
"""

from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType

DEVICES = frozenset(f"Q{i}" for i in range(1, 25))
TARGET = "Q7"
GROUPS = MappingProxyType({
    "all": DEVICES,
    "without_Q7": DEVICES - {"Q7"},
    "without_Q7_Q8": DEVICES - {"Q7", "Q8"},
    "without_Q8": DEVICES - {"Q8"},
    "first_12": frozenset(f"Q{i}" for i in range(1, 13)),
    "middle_12": frozenset(f"Q{i}" for i in range(7, 19)),
    "last_12": frozenset(f"Q{i}" for i in range(13, 25)),
})
# A private fixture used to check truthfulness, never to resolve ambiguity.
EXAMPLE_PASSED = frozenset("Q1 Q2 Q3 Q4 Q5 Q6 Q7 Q9 Q10".split())


@dataclass(frozen=True)
class Release:
    """Public count of passes. Omit high for an exact count. Bins include both ends."""

    group: str
    low: int
    high: int | None = None

    def __post_init__(self):
        if not isinstance(self.group, str) or self.group not in GROUPS:
            raise ValueError("Unknown public group")
        if self.high is None:
            object.__setattr__(self, "high", self.low)
        if type(self.low) is not int or type(self.high) is not int:
            raise ValueError("Count bounds must be integers")
        if not 0 <= self.low <= self.high <= len(GROUPS[self.group]):
            raise ValueError("Invalid count interval for this group")


def possible_q7(*releases: Release) -> frozenset[int]:
    """Return possible Q7 statuses (0 failed, 1 passed) using public data only."""
    if len(releases) > 2 or any(not isinstance(r, Release) for r in releases):
        raise ValueError("Expected at most two Release objects")
    groups = [GROUPS[r.group] for r in releases]
    # Partition non-target devices by their membership in both public groups.
    # For a cell of size m, any number of passes from 0 to m is attainable.
    cells = Counter(tuple(int(d in g) for g in groups) for d in DEVICES - {TARGET})
    totals = {(0,) * len(groups)}
    for pattern, size in cells.items():
        if not any(pattern):
            continue
        totals = {
            tuple(v + k * flag for v, flag in zip(state, pattern))
            for state in totals for k in range(size + 1)
        }
    result = frozenset(
        q for q in (0, 1) if any(
            all(r.low <= t + q * (TARGET in g) <= r.high
                for r, t, g in zip(releases, state, groups))
            for state in totals
        )
    )
    if not result:
        raise ValueError("No snapshot satisfies these releases")
    return result


def disclosed(passed: frozenset[str], *releases: Release) -> bool:
    """Validate the private snapshot separately, then score the public transcript."""
    if not isinstance(passed, (set, frozenset)) or not passed <= DEVICES:
        raise ValueError("Expected a set of known devices that passed")
    possible = possible_q7(*releases)
    for r in releases:
        if not r.low <= len(passed & GROUPS[r.group]) <= r.high:
            raise ValueError("Release contradicts the private snapshot")
    return len(possible) == 1


if __name__ == "__main__":
    a = Release("all", 9)
    b = Release("without_Q7", 8)
    for trial in [(a,), (b,), (a, b), (a, Release("without_Q7_Q8", 8)),
                  (a, Release("without_Q7", 8, 9))]:
        print(" + ".join(f"{r.group} [{r.low},{r.high}]" for r in trial),
              "possible Q7", sorted(possible_q7(*trial)),
              "disclosed", disclosed(EXAMPLE_PASSED, *trial))
