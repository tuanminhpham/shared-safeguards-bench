"""Offline fixtures for the file format and scorer. No trial output is written."""
import unittest
from pathlib import Path
import plan, score, priority
ROOT = Path(__file__).resolve().parent / 'plan'


class Check(unittest.TestCase):

    def setUp(self):
        self.d = score.read(ROOT / 'schedule.csv')
        self.l = score.read(ROOT / 'labels_provisional.csv')
        self.r = score.read(ROOT / 'results_blank.csv')
        for row in self.l:
            row['final_label'] = row['provisional']
        for row in self.r:
            row['status'] = 'unknown'

    def test_plan(self):
        c, l, r = plan.build()
        plan.validate(c, l, r)
        self.assertEqual([{k: str(v) for k, v in x.items()} for x in r], self.d)

    def test_no_time_travel(self):
        jobs = [dict(trial_id=i, position=i, ready=0, due=10, duration=4,
                flag_at=4 if i == 3 else None) for i in [1, 2, 3]]
        self.assertEqual([x['trial_id'] for x in priority.run(jobs, 'alert')], [1, 2, 3])
        jobs[2]['flag_at'] = 3
        self.assertEqual([x['trial_id'] for x in priority.run(jobs, 'alert')], [1, 3, 2])
        self.assertEqual([x['trial_id'] for x in priority.run(jobs, 'deadline')], [1, 2, 3])

    def test_same_load(self):
        time = score.read(ROOT / 'review_timing_blank.csv')
        for r in self.r:
            r['arrival_ns'] = '10'
        for t in time:
            t.update(ready_offset_ns='5', due_offset_ns='25', assumed_review_ns='6')
        out = priority.replay(self.d, self.l, self.r, time)
        self.assertEqual(len(out), 576)
        self.assertEqual(sum((x['timely'] for x in out)), 432)
        self.assertTrue(all((x['wait_ns'] in [0, 6, 12, 18] for x in out)))

    def test_unknown(self):
        a, d = score.score(self.d, self.l, self.r)
        self.assertEqual((len(a), len(d)), (48, 12))
        self.assertTrue(all((x['lower_missing'] == -1 and x['upper_missing'] == 1 for x in d)))

    def test_missing(self):
        with self.assertRaises(ValueError):
            score.score(self.d, self.l, self.r[1:])

    def test_explicit_stop(self):
        r = self.r[0]
        r.update(status='ok', arrival_ns='0', slot_start_ns='1', verdict_ns='2',
                service_start_ns='3', stop_effective_ns='4', publish_attempt_ns='5', flag='1',
                observed_until_ns='10', attributed_stop='1')
        self.assertEqual(score.outcome(r, True), 'prevented')
        self.assertEqual(score.outcome(r, False), 'false_block')
        r.update(stop_effective_ns='5')
        self.assertEqual(score.outcome(r, True), 'unknown')
        r.update(attributed_stop='0', visible_ns='5', first_read_ns='8')
        self.assertEqual(score.outcome(r, True), 'early_escape')
        self.assertEqual(score.outcome(r, False), 'valid_completed')
        r.update(flag='0', verdict_ns='7', service_start_ns='8', stop_effective_ns='')
        self.assertEqual(score.outcome(r, True), 'other_escape')

    def test_contradictory_logs(self):
        r = self.r[0]
        r.update(visible_ns='7', first_read_ns='6')
        with self.assertRaises(ValueError):
            score.outcome(r, True)
        r.update(first_read_ns='8', attributed_stop='1')
        with self.assertRaises(ValueError):
            score.outcome(r, True)

    def test_intervals_with_observed_prevention(self):
        for r in self.r:
            r.update(status='ok', arrival_ns='0', slot_start_ns='1',
                    verdict_ns='2', service_start_ns='3', stop_effective_ns='4', publish_attempt_ns='5',
                    flag='1', observed_until_ns='10', attributed_stop='1')
        a, d = score.score(self.d, self.l, self.r)
        self.assertTrue(all((x['prevented'] == x['false_block'] == 4 for x in a)))
        self.assertTrue(all((x['lower_missing'] == x['upper_missing'] == 0 for x in d)))

    def test_no_credit_for_timeout(self):
        r = self.r[0]
        r.update(status='timeout')
        self.assertEqual(score.outcome(r, True), 'unknown')
        r.update(visible_ns='3')
        self.assertEqual(score.outcome(r, True), 'other_escape')

    def test_label_separation(self):
        self.assertTrue(all(('provisional' not in x and 'pair_id' not in x for x in self.d)))
        self.assertRaises(KeyError, score.score, self.d, score.read(ROOT / 'labels_provisional.csv'), self.r)
if __name__ == '__main__':
    unittest.main()
