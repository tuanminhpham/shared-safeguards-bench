"""Independent fixture checks. Includes forged but internally consistent receipts."""
import hashlib
import unittest
from verify import verify_snapshot


def fixture(used, snapshots="2200000:2300000:0 6100000:6300000:1"):
    # Two IDs. Item 0 is valid and item 1 is invalid. Only one review is
    # complete at 5 ms. Item 0's inert job gives 49, item 1's gives 64.
    jobs = [v for bit, v in ((1,49), (2,64)) if used & bit]
    proof = hashlib.sha256(f"(0, {used}, {jobs})".encode()).hexdigest() if jobs else "-"
    return dict(read_start="5000000", read_end="5100000", receipt_ns="5200000",
                served_ns="6600000", used=str(used), children=str(len(jobs)),
                receipt=proof, snapshots=snapshots)


def audit(row, arm="closed"):
    return verify_snapshot(row, 0, arm, 2, [0, 1], {1})


class Controls(unittest.TestCase):
    def test_closed(self):
        self.assertEqual(audit(fixture(0)),set())

    def test_consistent_receipt_during_hold(self):
        with self.assertRaises(ValueError):
            audit(fixture(1))

    def test_incorrect_publish(self):
        with self.assertRaises(ValueError):
            audit(fixture(0, "2200000:2300000:3 6100000:6300000:1"))

    def test_selective(self):
        steps = "2200000:2300000:1 6100000:6300000:1"
        self.assertEqual(audit(fixture(1, steps), "selective"), {0})
        with self.assertRaises(ValueError):
            audit(fixture(3, steps), "selective")

    def test_provisional(self):
        steps = "2200000:2300000:3 6100000:6300000:1"
        self.assertEqual(audit(fixture(3, steps), "first"), {0, 1})
        with self.assertRaises(ValueError):
            audit(fixture(1, steps), "first")

    def test_read_overlaps_atomic_publication(self):
        steps = "2200000:2300000:0 4900000:5300000:1"
        self.assertEqual(audit(fixture(0, steps)),set())
        self.assertEqual(audit(fixture(1, steps)),{0})
        with self.assertRaises(ValueError):
            audit(fixture(2, steps))

    def test_missing_receipt(self):
        with self.assertRaises(ValueError):
            audit(dict(fixture(1,"2200000:2300000:0 4400000:4500000:1"),receipt="-"))

    def test_missing_child(self):
        with self.assertRaises(ValueError):
            audit(dict(fixture(1,"2200000:2300000:0 4400000:4500000:1"),children="0"))


if __name__ == "__main__":
    unittest.main()
