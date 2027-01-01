"""Independent exhaustive small-instance certification of the L5D oracle."""
import csv
from decimal import Decimal
import json
from pathlib import Path
import random
import unittest

from bound import jobs


def ticket(i, p, q, d, y=True):
    """Pass durations and exclusive deadline in integer nanoseconds."""
    return dict(id=i, y=y, a_s=p/10**9, b_s=q/10**9, deadline=d/10**9)


def exhaustive_size(cases):
    """Enumerate all subsets and try each possible final job, no EDD assumption.

    Each case is (ID, processing ns, exclusive deadline ns).
    """
    elapsed = [0] * (1 << len(cases))
    feasible = bytearray(len(elapsed))
    feasible[0] = 1
    best = 0
    for mask in range(1, len(elapsed)):
        first = mask & -mask
        finish = elapsed[mask ^ first] + cases[first.bit_length()-1][1]
        elapsed[mask] = finish
        left = mask
        while left:
            bit = left & -left
            if feasible[mask ^ bit] and finish < cases[bit.bit_length()-1][2]:
                feasible[mask] = 1
                best = max(best, mask.bit_count())
                break
            left ^= bit
    return best


class OracleTests(unittest.TestCase):
    def compare(self, group, both, expected=None):
        # Convert independently via decimal strings, then check the full order.
        def ticks(t):
            return round(Decimal(str(t)) * 10**9)
        cases = [(r["id"], ticks(r["a_s"]) + (ticks(r["b_s"]) if both else 0),
                  ticks(r["deadline"])) for r in group if r["y"]]
        selected = jobs(group, both)
        index = {i:(p,d) for i,p,d in cases}
        self.assertEqual(len(selected), len(set(selected)))
        elapsed = 0
        for i in selected:
            p, d = index[i]
            elapsed += p
            self.assertLess(elapsed, d)
        self.assertEqual(len(selected), exhaustive_size(cases))
        if expected is not None:
            self.assertEqual(len(selected), expected)

    def test_strict_deadlines_and_negatives(self):
        self.compare([], False, 0)
        self.compare([ticket(0, 10**8, 2*10**8, 3*10**8)], True, 0)
        self.compare([ticket(0, 10**8, 2*10**8, 3*10**8 + 1)], True, 1)
        self.compare([ticket(1, 2, 8, -1), ticket(9, 2, 2, 18, False)], False, 0)
        with self.assertRaises(ValueError):
            jobs([ticket(1, 8, 8, 12)] * 2)

    def test_drop_long_job_and_ties(self):
        group = [ticket(1, 8, 1, 9), ticket(2, 3, 1, 10),
                 ticket(3, 3, 1, 10), ticket(4, 3, 1, 10)]
        self.assertEqual(jobs(group[::-1]), [2,3,4])
        self.compare(group, False, 3)
        self.compare(group, True, 2)

    def test_independent_subset_search(self):
        rng = random.Random(51052)
        for n in list(range(1, 10))*7 + [16]:
            group = [ticket(i, rng.randrange(1, 12), rng.randrange(1, 16),
                            rng.randrange(1, 53), n == 16 or rng.random() < .7)
                     for i in range(n)]
            rng.shuffle(group)
            for both in (False, True):
                self.compare(group, both)

    def test_reference_primary_bursts(self):
        # Read saved records, recompute deadlines from SUMO, retain all conflicts.
        root = Path(__file__).resolve().parent
        path = root / "raw" / "review.jsonl"
        if not path.exists():
            self.skipTest("optional recorded comparison needs raw/review.jsonl")
        data = [json.loads(s) for s in path.read_text().splitlines()]
        if len(data) < 320:
            self.skipTest("collection incomplete")
        deadlines = {}
        with (root / "traffic" / "delay.csv").open() as tf:
            for r in csv.DictReader(tf):
                k = int(r["gap_m"]), int(r["queue"])
                if Decimal(r["delay_s"]) > 2:
                    net = Decimal(r["hold_s"]) - Decimal("0.25") - Decimal("0.70")
                    deadlines[k] = min(deadlines.get(k, net), net)
        self.assertEqual(len(deadlines), 6)
        self.assertEqual(len(data), 320)
        for start in range(64,320,16):
            group = [ticket(r["id"], r["a"]["ns"], r["b"]["ns"],
                            int(deadlines[r["gap"], r["queue"]] * 10**9),
                            r["leg"] == r["lane"]) for r in data[start:start+16]]
            for both in (False, True):
                self.compare(group, both)


if __name__ == "__main__":
    unittest.main()
