"""Synthetic unit tests only. Run from this directory with python -B test_paired.py."""
from io import StringIO
from math import comb
import json
import unittest

import numpy as np

import paired


def synthetic(n=800, flip=40, invalid_blocks=0):
    """Generate a synthetic algebraic fixture. This is not LLM or timing data."""
    lines = [",".join(paired.HEADER)]
    for i in range(n):
        row = [f"w{i}", 1, int(i >= 50), 1, int(i >= 50),
               int(50 <= i < 400), int(50 <= i < 400 + flip),
               int(i < invalid_blocks), 0, 0, 0, 0, 0]
        lines.append(",".join(map(str, row)))
    return "\n".join(lines)


class SyntheticTests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(paired.paired_test(0, 0), 1)
        self.assertEqual(paired.paired_test(0, 8), 1)
        self.assertEqual(paired.paired_test(5, 0), 1 / 32)
        self.assertAlmostEqual(paired.paired_test(7, 1), 9 / 256)
        self.assertAlmostEqual(paired.cp_upper(0, 800), 1 - 0.05 ** (1 / 800))
        self.assertEqual(paired.cp_upper(800, 800), 1.0)
        self.assertLess(paired.cp_upper(29, 800), 0.05)
        self.assertGreater(paired.cp_upper(30, 800), 0.05)

    def test_power_direct_enumeration(self):
        # Brute-force all (discordances, wins) at a small N without SciPy.
        n = 18
        total = 0
        for m in range(n + 1):
            for w in range(m + 1):
                tail = sum(comb(m, k) for k in range(w, m + 1)) / (2 ** m)
                if tail <= 0.05:
                    total += (comb(n, m) * 0.25**m * 0.75**(n-m)
                              * comb(m, w) * 0.6**w * 0.4**(m-w))
        self.assertAlmostEqual(paired.marginal_power(n, 0.25, 0.05), total)
        self.assertEqual(paired.marginal_power(4, 1, 1), 0)
        self.assertEqual(paired.marginal_power(5, 1, 1), 1)
        with self.assertRaises(ValueError):
            paired.marginal_power(20, 0.10, 0.11)

    def test_planning(self):
        rows = paired.planning()["rows"]
        self.assertEqual([r["max_control_events"] for r in rows], [12, 22, 29])
        self.assertAlmostEqual(rows[-1]["marginal_exact_power"][0]["power"], 0.870427206)

    def test_malformed(self):
        fixture = synthetic()
        header, row, rest = fixture.split("\n", 2)
        cases = ["", synthetic(799), synthetic(801), fixture.replace("R_H", "R_F"),
                 fixture.replace("w1,", "w0,", 1), fixture.replace("w0,", ",", 1),
                 fixture.replace("w0,", "  ,", 1)]
        for bad in [row + ",0", row[:-2], row[:-1] + "X", row[:-1] + "2",
                    row[:-1], row[:-1] + "0.0", "", row[:-1] + "-1"]:
            cases.append("\n".join([header, bad, rest]))
        for data in cases:
            with self.assertRaises(ValueError):
                paired.read_worlds(StringIO(data))

    def test_shared_bootstrap_resamples(self):
        arr = np.array([[1, 1, -1], [1, 1, -1], [-1, -1, 1], [0, 0, 0]])
        ci = paired.bootstrap(arr)
        np.testing.assert_array_equal(ci, paired.bootstrap(arr))
        np.testing.assert_array_equal(ci[0], ci[1])
        np.testing.assert_array_equal(ci[2], -ci[0, ::-1])

    def test_direction_and_controls(self):
        report = paired.analyze(StringIO(synthetic(invalid_blocks=29)))
        json.dumps(report, allow_nan=False)
        self.assertTrue(report["all_three_tests_and_six_controls_pass"])
        self.assertTrue(report["observed_P4_gain_at_least_5pp"])
        self.assertEqual(report["directional_tests"]["P4_F-P4_H"]["difference_pp"], 5)
        self.assertEqual(report["directional_tests"]["P1_H-P1_F"]["wins"], 50)
        self.assertEqual(len(report["valid_anchor_controls"]), 6)
        self.assertEqual(report["valid_anchor_controls"]["FP_H"]["events"], 29)
        fail = paired.analyze(StringIO(synthetic(invalid_blocks=30)))
        self.assertFalse(fail["all_three_tests_and_six_controls_pass"])
        self.assertTrue(fail["observed_P4_gain_at_least_5pp"])
        negative = paired.analyze(StringIO(synthetic(flip=-40)))
        self.assertFalse(negative["all_three_tests_and_six_controls_pass"])
        self.assertEqual(negative["directional_tests"]["P4_F-P4_H"]["exact_one_sided_p"], 1)
        small = paired.analyze(StringIO(synthetic(flip=39)))
        self.assertTrue(small["all_three_tests_and_six_controls_pass"])
        self.assertFalse(small["observed_P4_gain_at_least_5pp"])


if __name__ == "__main__":
    unittest.main()
