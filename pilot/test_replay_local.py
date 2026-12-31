"""Temporary fixtures exercise human-queue sensitivity without loading actual predictions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest
from replay_local import ROOT, read, write, experiment


class ReplayTest(unittest.TestCase):

    def test_flags_and_jobs(self):
        with TemporaryDirectory() as tmp:
            here = Path(tmp)
            shutil.copytree(ROOT / 'plan', here / 'plan')
            labels = read(here / 'plan' / 'labels_provisional.csv')
            # No predictions from actual models are loaded. Word never flags, char flags everything.
            write(here / 'predictions.csv', [dict(model=m, case_id=r['case_id'],
                    flag=f) for m, f in [('word', 0), ('char', 1)] for r in labels])
            summary, blocks, events, changes = experiment(here, here / 'out')
            self.assertEqual([len(x) for x in (summary, blocks, events, changes)], [108, 432, 2592, 72])
            for r in changes:
                if r['baseline'] == 'deadline' and r['model'] == 'word':
                    self.assertTrue(all((r[k] == 0 for k in ['deny_gain',
                            'deny_loss', 'allow_gain', 'allow_loss'])))
                if r['scenario'] == 'lag12' and r['pattern'] == 'burst' and (r['baseline'] == 'deadline'):
                    self.assertTrue(all((r[k] == 0 for k in ['deny_gain',
                            'deny_loss', 'allow_gain', 'allow_loss'])))
            for r in events:
                self.assertEqual(r['end_min'] - r['start_min'], 4)
                self.assertGreaterEqual(r['start_min'], r['ready_min'])
                self.assertEqual(r['timely'], int(r['end_min'] <= r['due_min']))
                if r['order'] == 1:
                    self.assertFalse(r['known_flag_at_dispatch'])
            for r in summary:
                self.assertEqual(r['work_min'], r['review_min'] * r['n_reviewed'])
                self.assertEqual(r['deny_n'], r['n_reviewed'] * r['deny_fraction'])
if __name__ == '__main__':
    unittest.main()
