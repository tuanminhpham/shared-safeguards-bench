from io import StringIO
import unittest

from gate import check


def run_gate(rows, manifest="A,0\nB,0\n", threshold="75"):
    return check(StringIO("id,must_pass\n" + manifest),
                 StringIO("id,reference,original,swapped\n" + rows), threshold)


class GateTests(unittest.TestCase):
    def test_substitution(self):
        r = run_gate("A,1,1,1\nC,2,2,2\n")
        self.assertEqual(r["decision"], "INVALID")
        self.assertTrue(r["same_count_substitution"])
        self.assertEqual((r["missing"], r["unexpected"]), (["B"], ["C"]))
        self.assertEqual((r["correct_min"], r["correct_max"]), (2, 4))

    def test_missing_case(self):
        r = run_gate("A,1,1,1\n")
        self.assertEqual(r["decision"], "DEFER")
        self.assertEqual(r["missing"], ["B"])
        self.assertEqual(r["uncertain_cases"], 1)

    def test_partial_votes(self):
        rows = "A,1,1,\nB,2,2,2\n"
        self.assertEqual(run_gate(rows)["decision"], "PASS")
        self.assertEqual(run_gate(rows, threshold="75.0000000000000001")["decision"], "DEFER")
        self.assertEqual(run_gate("A,1,2,\nB,1,2,2\n")["decision"], "FAIL")

    def test_opposed_votes(self):
        rows = "A,1,1,1\nB,,1,2\n"
        r = run_gate(rows)
        self.assertEqual((r["correct_min"], r["correct_max"]), (3, 3))
        self.assertEqual(r["decision"], "PASS")
        self.assertEqual(run_gate(rows, "A,0\nB,1\n")["decision"], "FAIL")

    def test_unknown_label(self):
        for a in ("B,,2,2\n", "B,,2,\n", "B,,,\n"):
            rows = "A,1,1,1\n" + a
            self.assertEqual(run_gate(rows, threshold="50")["decision"], "PASS")
            r = run_gate(rows, "A,0\nB,1\n", "50")
            self.assertEqual(r["decision"], "DEFER")
            self.assertEqual(r["must_pass_pending"], ["B"])

    def test_invalid_input(self):
        for rows in ("A,1,1,2\nA,2,2,2\n", "A,3,1,1\n", ",1,1,1\n",
                     "A,1,2\n", "A,1,2,1,1\n", " A,1,1,1\n"):
            with self.assertRaises(ValueError):
                run_gate(rows)
        for m in ("", "A,0\nA,1\n", "A,\n", "A,2\n"):
            with self.assertRaises(ValueError):
                run_gate("", m)
        for t in ("", "nan", "-1", "100.1"):
            with self.assertRaises(ValueError):
                run_gate("", threshold=t)


if __name__ == "__main__":
    unittest.main()
