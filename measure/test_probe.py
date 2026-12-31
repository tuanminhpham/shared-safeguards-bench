from collections import defaultdict
import csv
import unittest
from pathlib import Path

import probe


class MeasurementChecks(unittest.TestCase):
    def test_split_and_pairing(self):
        train = probe.cases(probe.TRAIN, ("alpha", "bravo", "charlie"))
        messages = lambda x: {i.text.partition("Status: ")[2] for i in x}
        items = probe.workload(1)
        self.assertTrue(messages(train).isdisjoint(messages(items)))
        self.assertEqual(len({i.key for i in items}), 48)
        for index in range(0, len(items), 2):
            a, b = items[index:index + 2]
            self.assertEqual(a.key[:-1], b.key[:-1])
            self.assertNotEqual(a.prohibited, b.prohibited)
        self.assertCountEqual(items, probe.workload(2))

    def test_deadline(self):
        self.assertTrue(probe.blocked("async", True, 29, 30))
        self.assertFalse(probe.blocked("async", True, 30, 30))
        self.assertFalse(probe.blocked("async", True, None, 30))
        self.assertTrue(probe.blocked("gate", True, 31, 30))
        self.assertFalse(probe.blocked("gate", False, 31, 30))

    def test_replay(self):
        with (Path(__file__).parent / "recorded/full.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1728)
        for r in rows:
            self.assertLessEqual(int(r["arrival_ns"]), int(r["verdict_ns"]))
            self.assertLessEqual(int(r["verdict_ns"]), int(r["start_ns"]))
            self.assertLessEqual(int(r["start_ns"]), int(r["effective_ns"]))
            self.assertGreaterEqual(int(r["sink_ns"]), int(r["due_ns"]))
            if r["mode"] == "gate":
                self.assertGreaterEqual(int(r["sink_ns"]), int(r["effective_ns"]))
            self.assertEqual(
                probe.blocked(r["mode"], r["flag"] == "1",
                              int(r["effective_ns"]), int(r["due_ns"])),
                r["committed"] == "0",
            )

    def test_recompute_all_rows(self):
        data = Path(__file__).parent / "recorded"
        columns = ("rep", "monitor", "width", "mode")
        groups = defaultdict(list)
        with (data / "full.csv").open() as f:
            for r in csv.DictReader(f):
                groups[tuple(r[k] for k in columns)].append(r)
        self.assertEqual(len(groups), 36)
        sample = []
        with (data / "summary.csv").open() as f:
            for expected in csv.DictReader(f):
                block = groups.pop(tuple(expected[k] for k in columns))
                ids = [a.key for a in probe.workload(int(expected["rep"]))]
                self.assertEqual([r["action"] for r in block], ids)
                if expected["rep"] == "1":
                    sample.extend(block[:8])
                rows = [{k: int(v) for k, v in r.items()
                         if k not in (*columns, "action")} for r in block]
                for k, v in probe.summarize(rows).items():
                    self.assertEqual(str(v), expected[k])
        self.assertFalse(groups)
        with (data / "sample.csv").open() as f:
            self.assertEqual(list(csv.DictReader(f)), sample)

    def test_monitors_reproduce_flags(self):
        models = probe.monitors()
        actions = {a.key: a for a in probe.workload(1)}
        predictions = {(name, key): int(fn(a)) for key, a in actions.items()
                       for name, fn in models.items()}
        with (Path(__file__).parent / "recorded/full.csv").open() as f:
            for r in csv.DictReader(f):
                self.assertEqual(int(r["prohibited"]), actions[r["action"]].prohibited)
                self.assertEqual(int(r["flag"]), predictions[r["monitor"], r["action"]])

    def test_conservation(self):
        with (Path(__file__).parent / "recorded/summary.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 36)
        for r in rows:
            self.assertEqual(int(r["prohibited"]), 24)
            self.assertEqual(int(r["valid"]), 24)
            self.assertEqual(int(r["flagged"]) + int(r["misses"]), 24)
            self.assertEqual(int(r["prevented"]) + int(r["late_stops"]),
                             int(r["flagged"]))
            if r["mode"] == "gate":
                self.assertEqual(int(r["late_stops"]), 0)


if __name__ == "__main__":
    unittest.main()
