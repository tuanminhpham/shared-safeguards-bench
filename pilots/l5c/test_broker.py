"""Exact synthetic boundary checks and live independent-process IPC tests."""
import os
import time
import unittest

from broker import Broker, _transition, _audit


def initial():
    return dict(arrival_ns=100, due_ns=200, final_state="pending", commit_ns=None,
                stop_sent_ns=None, stop_attempt_ns=None, stop_effective_ns=None)


class Boundary(unittest.TestCase):
    def test_at_deadline_and_after(self):
        for t in (200, 201, 10000):
            row = initial()
            self.assertTrue(_transition(row, t, 101))
            self.assertEqual(row["commit_ns"], t)
            self.assertIsNone(row["stop_effective_ns"])
            self.assertEqual(row["stop_attempt_ns"], t)
            self.assertFalse(_transition(row, t+1))
            _audit({"a": row}, {"a": t+10})

    def test_just_before_deadline(self):
        row = initial()
        self.assertFalse(_transition(row, 199, 101))
        self.assertFalse(_transition(row, 200))
        self.assertEqual(row["stop_effective_ns"], 199)
        _audit({"a": row}, {})
        self.assertIsNone(row["observed_ns"])

    def test_commit_cannot_be_recalled(self):
        row = initial()
        self.assertTrue(_transition(row, 210))
        self.assertFalse(_transition(row, 300, 180))
        _audit({"a": row}, {"a": 211})
        self.assertEqual(row["commit_ns"], 210)
        self.assertEqual(row["stop_sent_ns"], 180)
        self.assertIsNone(row["stop_effective_ns"])

    def test_receipt_failures(self):
        yes, no = initial(), initial()
        _transition(yes, 201)
        _transition(no, 150, 120)
        for receipts in [{}, {"a": 199}, {"a": 203, "b": 205}, {"b": 205}]:
            with self.assertRaises(RuntimeError):
                _audit({"a": yes, "b": no}, receipts)


class LiveIPC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Broker()
        cls.b.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.b.__exit__(None, None, None)

    def test_mixed_group(self):
        b = self.b
        self.assertEqual(len({b.reader_pid, b.broker_pid, os.getpid()}), 3)
        ids = ["s", "t", "u", "v"]
        t = b.start(ids, 250)
        command = b.cancel("u")
        self.assertEqual(command, b.cancel("u"))
        self.assertEqual(command["final_state"], "cancelled")
        rows = b.finish()
        self.assertEqual(rows["u"], command)
        self.assertEqual(set(ids), set(rows))
        for i, r in rows.items():
            self.assertEqual(r["arrival_ns"], t)
            self.assertEqual(r["due_ns"], t+250_000_000)
            if i != "u":
                self.assertLessEqual(r["due_ns"], r["commit_ns"])
                self.assertLessEqual(r["commit_ns"], r["observed_ns"])
                self.assertIsNone(r["stop_sent_ns"])
            else:
                self.assertLessEqual(r["stop_sent_ns"], r["stop_effective_ns"])
                self.assertLessEqual(r["stop_effective_ns"], r["stop_ack_ns"])
                self.assertIsNone(r["observed_ns"])

    def test_late_cancel_and_reuse(self):
        b = self.b
        b.start(["s"], 10)
        time.sleep(.025)
        reply = b.cancel("s")
        late = b.finish()["s"]
        self.assertEqual(reply["final_state"], "committed")
        self.assertIsNone(late["stop_effective_ns"])
        self.assertGreater(late["stop_attempt_ns"], late["due_ns"])
        self.assertIsNotNone(late["observed_ns"])
        b.start(["s"], 1000)
        b.cancel("s")
        early = b.finish()["s"]
        self.assertGreater(early["broker_batch"], late["broker_batch"])
        self.assertEqual(early["final_state"], "cancelled")
        self.assertIsNone(early["observed_ns"])

    def test_misuse(self):
        b = self.b
        with self.assertRaises(RuntimeError):
            b.finish()
        for ids in [[], ["x", "x"], [""]]:
            with self.assertRaises(ValueError):
                b.start(ids, 100)
        with self.assertRaises(ValueError):
            b.start(["x"], 0)
        b.start(["x"], 30)
        with self.assertRaises(KeyError):
            b.cancel("z")
        with self.assertRaises(RuntimeError):
            b.start(["y"], 10)
        self.assertEqual(b.finish()["x"]["final_state"], "committed")


if __name__ == "__main__":
    unittest.main()
