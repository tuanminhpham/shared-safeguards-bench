"""Offline transport checks, including independent integer-time link arithmetic."""
import csv
from decimal import Decimal
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
NS = 10**9
PROP = NS // 10


def read(file):
    with (ROOT / file).open() as f:
        return list(csv.DictReader(f))


def wire(nbytes):
    # Exact ns at 2,000,000 bits/s for IPv4, UDP and PPP.
    return (nbytes + 20 + 8 + 2) * 8 * NS // 2_000_000


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.summary = read('uplink.csv')
        self.raw = read('packets.csv')
        self.up = [r for r in self.raw if r['direction'] == 'up']
        self.down = [r for r in self.raw if r['direction'] == 'down']

    def test_traffic(self):
        self.assertEqual(len(self.summary), 16)
        self.assertEqual(len(self.raw), 1040)
        self.assertEqual(len(self.up), 1024)
        self.assertEqual(len(self.down), 16)
        self.assertEqual(sum(int(r['payload_bytes']) for r in self.up), 16 * 65536)
        self.assertEqual(sum(int(r['payload_bytes']) for r in self.down), 16 * 512)

    def test_uplink(self):
        for n, r in enumerate(self.up):
            self.assertEqual((int(r['position']), int(r['sequence'])), divmod(n, 64))
            self.assertEqual(int(r['payload_bytes']), 1024)
            self.assertEqual(int(r['sent_ns']), 0)
            self.assertEqual(int(r['received_ns']), PROP + (n + 1) * wire(1024))

    def test_reply(self):
        for i, r in enumerate(self.down):
            self.assertEqual((int(r['position']), int(r['sequence'])), (i, 0))
            self.assertEqual(int(r['payload_bytes']), 512)
            self.assertEqual(r['sent_ns'], self.up[64*i+63]['received_ns'])
            self.assertEqual(int(r['received_ns']) - int(r['sent_ns']), PROP + wire(512))

    def test_projection(self):
        for i, s in enumerate(self.summary):
            self.assertEqual(int(s['position']), i)
            t = int(self.up[64*i+63]['received_ns'])
            self.assertEqual(Decimal(s['up_s']) * NS, t)
            self.assertEqual(Decimal(s['down_s']) * NS, int(self.down[i]['received_ns']) - t)


if __name__ == '__main__':
    unittest.main()
