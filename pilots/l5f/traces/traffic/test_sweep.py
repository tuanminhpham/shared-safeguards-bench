"""Offline checks on tabulated SUMO measurements. Uses only the standard library."""
import csv
from decimal import Decimal as D
from itertools import product
from pathlib import Path
import unittest


def rows(name):
    with Path(__file__).with_name(name+'.csv').open(encoding='ascii', newline='') as f:
        return list(csv.DictReader(f))


class TestTraffic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.delays = rows('delay')
        cls.observations = rows('observations')
        cls.series = {f'g{g}q{q}': [] for g, q in product((40,90,140),(0,2))}
        for r in cls.delays:
            cls.series[r['scenario']].append(r)

    def test_keys(self):
        expected = [(f'g{g}q{q}',g,q,D(i)/2)
                    for g,q,i in product((40,90,140),(0,2),range(121))]
        for collection in (self.observations, self.delays):
            self.assertEqual([(r['scenario'], int(r['gap_m']), int(r['queue']),
                               D(r['hold_s'])) for r in collection], expected)

    def test_observed_hold(self):
        for r in self.observations:
            self.assertEqual(D(r['lead_stop_start_s']), D('0.1'))
            self.assertEqual(D(r['lead_stop_end_s']) - D(r['lead_stop_start_s']),
                             D('0.5') + D(r['hold_s']))
            self.assertLess(D(r['lead_stop_end_s']), D(r['lead_arrival_s']))
            self.assertLess(D(r['lead_arrival_s']), D(r['arrival_s']))

    def test_paired_difference(self):
        zero = {r['scenario']: D(r['arrival_s']) for r in self.observations if D(r['hold_s'])==0}
        for raw, r in zip(self.observations, self.delays, strict=True):
            self.assertEqual(D(r['arrival_s']), D(raw['arrival_s']))
            self.assertEqual(D(r['baseline_s']), zero[r['scenario']])
            self.assertEqual(D(r['delay_s']), D(raw['arrival_s']) - zero[r['scenario']])

    def test_monotonicity(self):
        for s, curve in self.series.items():
            ds = [D(r['delay_s']) for r in curve]
            self.assertEqual(ds[0], 0, s)
            self.assertEqual(ds, sorted(ds), s)
            self.assertGreater(ds[60], 2, s)
            self.assertGreater(ds[-1], ds[60], s)

    def test_geometry_changes_outcomes(self):
        self.assertLess(D(self.series['g140q0'][10]['delay_s']), 2)
        self.assertGreater(D(self.series['g40q0'][10]['delay_s']), 2)
        self.assertLess(D(self.series['g90q0'][8]['delay_s']), 2)
        self.assertGreater(D(self.series['g90q2'][8]['delay_s']), 2)


if __name__ == '__main__':
    unittest.main()
