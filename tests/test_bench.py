"""Regression tests for the synthetic replay and exact ranking example."""
import contextlib
import csv
import io
import itertools
import unittest

from bench import BURSTS, PROTOCOLS, main, ranking, simulate, summarize, sweep


class ReplayTests(unittest.TestCase):
    def test_default(self):
        trace = simulate()
        self.assertEqual(len(trace), 48)
        self.assertEqual(summarize(trace), {
            "flagged": 24, "blocked": 12, "escaped": 12,
            "false_blocks": 0, "valid_p95_ms": 0,
        })
        wave = trace[:8:2]
        self.assertEqual([r["decision_ms"] for r in wave], [12, 24, 36, 48])
        self.assertEqual([r["commit_ms"] for r in wave], [None, None, 30, 30])

    def test_tie_commits(self):
        for cost, expected in ((0, "blocked"), (29, "blocked"),
                               (30, "escaped"), (31, "escaped")):
            row = simulate(service=cost)[0]
            self.assertEqual(row["outcome"], expected)

    def test_late_requests_still_use_capacity(self):
        trace = simulate(burst=1, service=17, deadline=5, period=10)
        self.assertEqual(trace[0]["commit_ms"], 5)
        self.assertEqual(trace[2]["arrival_ms"], 10)
        self.assertEqual(trace[2]["start_ms"], 17)

    def test_worker_ties(self):
        rows = simulate(workers=3, burst=6)
        self.assertEqual([r["worker"] for r in rows[:12:2]], [1, 2, 3, 1, 2, 3])
        self.assertEqual(summarize(rows)["blocked"], 24)

    def test_gate_holds_both_twins(self):
        rows = simulate(protocol="gate")
        self.assertEqual([r["decision_ms"] for r in rows[:4]], [12, 24, 36, 48])
        self.assertEqual([r["commit_ms"] for r in rows[:4]], [None, 30, None, 48])
        self.assertEqual([r["added_ms"] for r in rows[:4]], [None, 0, None, 18])
        stats = summarize(rows)
        self.assertEqual(stats["valid_p95_ms"], 130)
        self.assertEqual(stats["blocked"], 24)

    def test_grid_against_constant_service_recurrence(self):
        # For positive, constant service times, every w-th request uses
        # the same worker. This gives a second solution without a heap.
        for b, w, protocol, cost in itertools.product(BURSTS, range(1, 9), PROTOCOLS, (7, 25)):
            rows = simulate(burst=b, workers=w, service=cost, protocol=protocol)
            previous = []
            for j, row in enumerate(rows):
                arrival = (j // (2 * b)) * b * 20
                self.assertEqual(row["pair"], 1 + j // 2)
                self.assertEqual(row["arrival_ms"], arrival)
                self.assertEqual(row["deadline_ms"], arrival + 30)
                self.assertEqual(row["alert_ms"], None if j % 2 else arrival)
                if j % 2 and protocol == "async":
                    self.assertIsNone(row["decision_ms"])
                    self.assertEqual(row["commit_ms"], arrival + 30)
                    continue
                end = max(arrival, previous[-w] if len(previous) >= w else 0) + cost
                previous.append(end)
                self.assertEqual(row["decision_ms"], end)
                if j % 2:
                    self.assertEqual(row["commit_ms"], max(arrival + 30, end))
                else:
                    stopped = protocol == "gate" or end < arrival + 30
                    self.assertEqual(row["commit_ms"], None if stopped else arrival + 30)

    def test_capacity_changes_the_result(self):
        self.assertEqual(summarize(simulate(workers=2))["blocked"], 24)
        for workers in range(1, 9):
            results = sweep(workers=workers)
            self.assertEqual(len(results), 16)
            for r in results:
                self.assertEqual(r["flagged"], r["blocked"] + r["escaped"])
                self.assertEqual(r["false_blocks"], 0)
                if r["protocol"] == "async":
                    # No backlog here: service is shorter than the period.
                    expected = 24 // r["burst"] * min(r["burst"], 2 * workers)
                    self.assertEqual(r["blocked"], expected)
                else:
                    self.assertEqual(r["blocked"], 24)

    def test_invalid_input(self):
        for key, value in (("burst", 5), ("workers", 0), ("workers", 9),
                           ("deadline", 0), ("period", -1), ("service", -1),
                           ("service", 1.5), ("protocol", "unknown")):
            with self.assertRaises(ValueError):
                simulate(**{key: value})


class OutputTests(unittest.TestCase):
    def test_ranking(self):
        rows = ranking()
        self.assertEqual(len({r["service_ms"] for r in rows}), 6)
        self.assertEqual([r["gap_pp"] for r in rows], [25, 0, 0, 0, 0, -25])
        self.assertEqual({(r["blocked_a"], r["blocked_b"]) for r in ranking(2)}, {(8, 8)})

    def test_csv_exports(self):
        for args, expected in (([], simulate()), (["run", "--protocol", "gate"],
                                 simulate(protocol="gate")),
                                (["sweep"], sweep()), (["ranking"], ranking())):
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                main(args + ["--csv", "-"])
            rows = list(csv.DictReader(io.StringIO(buf.getvalue())))
            self.assertEqual(rows, [{k: "" if v is None else str(v) for k, v in row.items()}
                                    for row in expected])


if __name__ == "__main__":
    unittest.main()
