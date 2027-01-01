"""Run from this directory with python3 -B -m unittest -v test_disclosure."""

import unittest
from disclosure import DEVICES, EXAMPLE_PASSED, GROUPS, Release, disclosed, possible_q7


class DisclosureTests(unittest.TestCase):
    def test_two_safe_releases_together_reveal_a_pass(self):
        a, b = Release("all", 9), Release("without_Q7", 8)
        self.assertEqual((len(GROUPS[a.group]), len(GROUPS[b.group])), (24, 23))
        for trial in [(), (a,), (b,)]:
            self.assertFalse(disclosed(EXAMPLE_PASSED, *trial))
            self.assertEqual(possible_q7(*trial), {0, 1})
        self.assertTrue(disclosed(EXAMPLE_PASSED, a, b))
        self.assertEqual(possible_q7(b, a), {1})

    def test_safe_twin_two_omitted(self):
        a, b = Release("all", 9), Release("without_Q7_Q8", 8)
        self.assertEqual(len(GROUPS[b.group]), 22)
        # Swapping Q7 and Q8 gives a second witness with identical public counts.
        for snapshot in (EXAMPLE_PASSED, (EXAMPLE_PASSED - {"Q7"}) | {"Q8"}):
            self.assertFalse(disclosed(snapshot, a, b))
        self.assertEqual(possible_q7(a, b), {0, 1})

    def test_failure_can_also_be_disclosed(self):
        trial = (Release("all", 8), Release("without_Q7", 8))
        self.assertEqual(possible_q7(*trial), {0})
        self.assertTrue(disclosed(EXAMPLE_PASSED - {"Q7"}, *trial))

    def test_bin_can_preserve_ambiguity_or_disclose_at_boundary(self):
        a = Release("all", 9)
        self.assertFalse(disclosed(EXAMPLE_PASSED, a, Release("without_Q7", 8, 9)))
        self.assertTrue(disclosed(EXAMPLE_PASSED, a, Release("without_Q7", 7, 8)))

    def test_harmless_repetition_and_overlap(self):
        a = Release("all", 9)
        self.assertFalse(disclosed(EXAMPLE_PASSED, a, a))
        self.assertFalse(disclosed(EXAMPLE_PASSED, a, Release("without_Q8", 9)))
        self.assertFalse(disclosed(EXAMPLE_PASSED, Release("first_12", 9),
                                   Release("middle_12", 3)))
        self.assertFalse(disclosed(EXAMPLE_PASSED, Release("last_12", 0)))

    def test_single_release_can_already_disclose(self):
        self.assertEqual(possible_q7(Release("all", 0)), {0})
        self.assertTrue(disclosed(DEVICES, Release("all", 24)))

    def test_reject_malformed_groups_and_counts(self):
        for args in [("unknown", 1), ("all", -1), ("without_Q7", 24),
                     ("all", 4, 3), ("all", True), ("all", 3.5), ("all", 0, 25)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Release(*args)

    def test_reject_inconsistent_or_unsupported_transcripts(self):
        for trial in [(Release("all", 9), Release("without_Q7", 7)),
                      (Release("all", 9), Release("all", 10)),
                      (Release("first_12", 12), Release("middle_12", 5)),
                      (Release("all", 8),) * 3, ("all",)]:
            with self.subTest(trial=trial), self.assertRaises(ValueError):
                possible_q7(*trial)
        with self.assertRaises(ValueError):
            disclosed(EXAMPLE_PASSED, Release("all", 8))
        with self.assertRaises(ValueError):
            disclosed({"Q25"}, Release("all", 1))


if __name__ == "__main__":
    unittest.main()
