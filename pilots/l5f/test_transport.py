"""Unit and provenance checks for offline timing."""
import csv
from decimal import Decimal
from pathlib import Path
import unittest

from transport import ack_ms, geometries, road_ms, uplink_ms


class TransportTest(unittest.TestCase):
    def test_wire(self):
        for k in range(16):
            # A 16-position FIFO burst, 64 packets/request, one-way delay 100 ms.
            ns = 100_000_000 + (k + 1) * 64 * (1024 + 30) * 4000
            self.assertEqual(uplink_ms(k), (ns + 999_999) // 1_000_000)
        self.assertEqual(ack_ms(), 103)

    def test_grid(self):
        self.assertEqual(geometries(), ["g140q0", "g140q2", "g40q0", "g40q2", "g90q0", "g90q2"])
        path = Path(__file__).parent / "traces" / "traffic" / "observations.csv"
        with path.open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 726)
        for row in rows:
            g = row["scenario"]
            h = int(Decimal(row["hold_s"]) * 1000)
            t = int(Decimal(row["arrival_s"]) * 1000)
            self.assertEqual(road_ms(g, h), t)
            if h:
                self.assertEqual(road_ms(g, h - 499), t)
                self.assertEqual(road_ms(g, h - 1), t)

    def test_boundary(self):
        self.assertEqual(road_ms("g40q0", 0), 13700)
        self.assertEqual(road_ms("g40q0", 1), 14200)
        for g in geometries():
            for extra in (1, 333, 600, 23000):
                self.assertEqual(road_ms(g, 60000+extra), road_ms(g, 60000)+extra)

    def test_invalid(self):
        for pos in (True, -1, 16, 2.0, "0"):
            with self.assertRaises(ValueError):
                uplink_ms(pos)
        with self.assertRaises(ValueError):
            road_ms("unknown", 0)
        for hold in (False, -1, 0.5, "1"):
            with self.assertRaises(ValueError):
                road_ms("g40q0", hold)


if __name__ == "__main__":
    unittest.main()
