"""Regression and randomized checks of every admission baseline."""
import random
import unittest
from solvers import POLICIES, solve


class TestSolvers(unittest.TestCase):
    def test_three_way(self):
        batch = (6, 4, 5), [(3, 0, 1)] * 3, [1, 3, 4]
        self.assertEqual(solve("independent", *batch), (0, 1, 2))
        self.assertEqual(solve("pairwise", *batch), (0, 1, 2))
        self.assertEqual(solve("all_or_none", *batch), ())
        self.assertEqual(solve("fifo", *batch), (0, 1))
        for name in ["greedy", "strong", "dp", "oracle"]:
            self.assertEqual(solve(name, *batch), (1, 2))

    def test_one_heavy(self):
        batch = (6, 3, 5), [(6, 1, 0), (3, 1, 0), (3, 1, 0)], [5, 4, 4]
        self.assertEqual(solve("greedy", *batch), (0,))
        for name in ["strong", "dp", "oracle"]:
            self.assertEqual(solve(name, *batch), (1, 2))

    def test_strong_local_maximum(self):
        batch = ((6, 6, 6),
                 [(1, 3, 3), (2, 1, 0), (3, 1, 1), (1, 1, 0), (3, 1, 3), (2, 2, 1)],
                 [6, 1, 3, 2, 5, 5])
        self.assertEqual(solve("strong", *batch), (0, 3, 4))
        for name in ["dp", "oracle"]:
            self.assertEqual(solve(name, *batch), (0, 2, 5))

    def test_tie_breaks(self):
        for name in ["dp", "oracle"]:
            self.assertEqual(solve(name, (2, 4, 6), [(2, 0, 0)] + [(1, 0, 0)]*3,
                                   [2, 1, 1, 1]), (1, 2))
            self.assertEqual(solve(name, (2, 2, 2), [(1, 0, 0), (0, 2, 0),
                                                     (2, 0, 0), (0, 1, 0)],
                                   [1, 1, 1, 1]), (0, 1))

    def test_boundaries(self):
        for name in POLICIES:
            self.assertEqual(solve(name, (1, 2, 3), [], []), ())
            self.assertEqual(solve(name, (1, 2, 3), [(1, 2, 3)], [9]), (0,))
            self.assertEqual(solve(name, (1, 2, 3), [(1, 2, 0), (0, 0, 3)], [9, 1]), (0, 1))
            for loads, vals in [([(1, 0, 0)], []), ([(1, 0, 0)]*9, [9]*9),
                                ([(1, 2, 4)], [3]), ([(1, 0, 0)], [-1]),
                                ([(1, 0)], [1]), ([(0, 0, 0)], [2]), ([(0, -1, 0)], [5])]:
                with self.assertRaises(ValueError):
                    solve(name, (1, 2, 3), loads, vals)
        with self.assertRaises(ValueError):
            solve("missing", (1, 1, 1), [], [])

    def test_randomized(self):
        r = random.Random(52311)
        for k in range(180):
            n = k % 9
            bud = tuple(r.randint(1, 15) for _ in range(3))
            loads = [tuple(r.randint(0, x) for x in bud) for _ in range(n)]
            loads = [a if any(a) else (0, 0, 1) for a in loads]
            weights = [r.randint(1, 8) for _ in range(n)]
            decisions = {p: solve(p, bud, loads, weights) for p in POLICIES}
            self.assertEqual(decisions["dp"], decisions["oracle"])
            self.assertEqual(decisions["independent"], tuple(range(n)))

            def score(s):
                return sum(weights[i] for i in s), len(s), tuple(-i for i in s)

            def feasible(s):
                return all(sum(loads[i][j] for i in s) <= bud[j] for j in range(3))

            for policy, picked in decisions.items():
                self.assertEqual(picked, tuple(sorted(set(picked))))
                if policy == "pairwise":
                    self.assertTrue(all(feasible((i, j)) for i in picked for j in picked if i < j))
                if policy not in ("independent", "pairwise"):
                    self.assertTrue(feasible(picked))
                if feasible(picked):
                    self.assertLessEqual(score(picked), score(decisions["oracle"]))
            self.assertGreaterEqual(score(decisions["strong"]), score(decisions["fifo"]))
            self.assertGreaterEqual(score(decisions["strong"]), score(decisions["greedy"]))


if __name__ == "__main__":
    unittest.main()
