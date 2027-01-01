import json
import unittest
from copy import deepcopy
from unittest.mock import patch

import atomic
from atomic import trial, validate


class ConcurrentChecks(unittest.TestCase):
    b = (6, 6, 6)
    a = [(2, 1, 1)] * 6

    def test_joint_excess(self):
        for mode, count in (("snapshot", 6), ("atomic", 3)):
            rows = trial(self.b, self.a, mode)
            self.assertEqual(sum(r["admitted"] for r in rows), count)
            self.assertEqual(rows[-1]["after"], (2 * count, count, count))
            self.assertTrue(validate(self.b, self.a, mode, json.loads(json.dumps(rows))))
            self.assertEqual(len({r["thread_id"] for r in rows}), 6)
            self.assertLessEqual(max(r["read_ns"] for r in rows), rows[0]["enter_ns"])

    def test_fit_at_boundary(self):
        for mode in ("snapshot", "atomic"):
            rows = trial(self.b, [(1, 1, 1)] * 6, mode)
            self.assertTrue(all(r["admitted"] for r in rows))
            self.assertEqual(rows[-1]["after"], self.b)

    def test_order_specific_recheck(self):
        a = [(6, 0, 0), (2, 2, 0), (0, 0, 4), (0, 3, 0), (2, 1, 1), (0, 0, 3)]
        rows = trial(self.b, a, "atomic")
        available = list(self.b)
        for r in rows:
            load = a[r["i"]]
            self.assertEqual(r["admitted"], all(l <= u for l, u in zip(load, available)))
            if r["admitted"]:
                available = [u - l for l, u in zip(load, available)]

    def test_trace_tampering(self):
        rows = trial(self.b, self.a, "snapshot")
        for key, bad in [("i", rows[0]["i"]), ("thread_id", rows[0]["thread_id"]),
                         ("snapshot", (1, 1, 1)), ("before", (1, 1, 1)),
                         ("after", (0, 0, 0)), ("read_ns", rows[0]["enter_ns"] + 1),
                         ("enter_ns", 0), ("done_ns", 0), ("admitted", False),
                         ("admitted", 1)]:
            with self.subTest(field=key):
                new = deepcopy(rows)
                new[-1][key] = bad
                with self.assertRaises(ValueError):
                    validate(self.b, self.a, "snapshot", new)
        with self.assertRaises(ValueError):
            validate(self.b, self.a, "snapshot", rows[:-1])
        with self.assertRaises(ValueError):
            validate(self.b, self.a, "atomic", rows)

    def test_invalid(self):
        for args in [(self.b, self.a, "other"), (self.b, [], "atomic"),
                     (self.b, [(7, 1, 1)], "atomic"), ((0, 1, 1), self.a, "snapshot")]:
            with self.assertRaises(ValueError):
                trial(*args)

    def test_worker_failure_releases_waiters(self):
        original = atomic.get_native_id
        counter = iter(range(6))
        def fail_one():
            if next(counter) == 2:
                raise RuntimeError("test failure")
            return original()
        with patch.object(atomic, "get_native_id", fail_one):
            with self.assertRaises(RuntimeError):
                trial(self.b, self.a, "atomic")


if __name__ == "__main__":
    unittest.main()
