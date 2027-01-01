import unittest

from packets import simulate


class PacketTests(unittest.TestCase):
    def test_alone_vs_together(self):
        c, p, a, b = (8, 8, 8), (3, 3, 3), (4, 3, 0), (4, 3, 0)
        for one in (a, b):
            self.assertEqual(simulate(c, p, [one])["protected_late"], 0)
        self.assertEqual(simulate(c, p, [a, b]), {
            "protected_sent": 90, "protected_late": 40, "extra_sent": 140,
            "extra_late": 0, "links_late": 2, "per_link": [30, 10, 0]})
        r = simulate(c, p, [a, b], "priority")
        self.assertEqual((r["protected_late"], r["extra_late"]), (0, 40))

    def test_end_slot_inclusive_and_no_load(self):
        for mode in ("fifo", "shuffle", "priority"):
            for rows in ([], [(0, 0, 0)], [(1, 2, 3)]):
                r = simulate((2, 3, 4), (1, 1, 1), rows, mode, frames=1)
                self.assertEqual((r["protected_late"], r["extra_late"]), (0, 0))

    def test_full_loss_and_expiration_on_frame_boundary(self):
        r = simulate((2, 2, 2), (2, 0, 1), [(6, 5, 4)], frames=3)
        self.assertEqual((r["per_link"], r["extra_late"]), ([6, 0, 3], 27))

    def test_exhaustive_small_queues(self):
        for c in range(1, 6):
            for p in range(c + 1):
                for x in range(8):
                    short = max(p + x - c, 0)
                    for mode in ("fifo", "shuffle", "priority"):
                        r = simulate((c, 1, 1), (p, 1, 1), [(x, 0, 0)],
                                     mode, seed=38, frames=5)
                        late = r["protected_late"]
                        self.assertEqual(late + r["extra_late"], 5 * short)
                        self.assertTrue(0 <= late <= 5 * min(short, p))
                        if mode == "fifo":
                            self.assertEqual(late, 5 * min(short, p))
                        if mode == "priority":
                            self.assertEqual(late, 0)

    def test_shuffle_is_paired_and_reproducible(self):
        def trial(x, seed):
            return simulate((8, 8, 8), (5, 5, 5), [(x, 7, 0)], "shuffle", seed)
        s = trial(7, 91)
        self.assertEqual(s, trial(7, 91))
        self.assertNotEqual(s, trial(7, 90))
        self.assertTrue(0 < s["per_link"][0] < 40)
        for x in range(4, 12):
            for first, second in zip(trial(x, 91)["per_link"],
                                     trial(x + 1, 91)["per_link"]):
                self.assertLessEqual(first, second)
            self.assertEqual(trial(x, 91)["per_link"][1], s["per_link"][1])

    def test_bad_input(self):
        c, p = (3, 3, 3), (2, 2, 2)
        for args in [((3, 2), p, []), ((0, 2, 2), p, []), (p, c, []),
                     (c, p, [(0, -1, 0)]), (c, p, [(2.2, 0, 1)]),
                     (c, p, [], "invalid"), (c, p, [], "fifo", 0, 0)]:
            with self.assertRaises(ValueError):
                simulate(*args)


if __name__ == "__main__":
    unittest.main()
