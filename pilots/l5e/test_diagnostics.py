import unittest
from diagnostics import smallest,stale,pure
from observations import MODELS,TRUTH,PRIMARY
from network import excess,choices_per_site
from tickets import select
from solvers import solve
from packets import simulate
from itertools import combinations
class Diagnostics(unittest.TestCase):
    def test_minimum(self):
        b=(18,)*3;l=[(1,2,3),(8,1,0),(9,1,0),(2,3,1)]
        q=smallest([0,1,2,3],l,b)
        self.assertEqual(q,(1,2,3))
        for k in combinations(q,2):self.assertFalse(excess(b,[l[i]for i in k]))
    def test_intent(self):
        rows=list(pure({m:TRUTH for m in MODELS}))
        self.assertEqual(len(rows),48)
        self.assertEqual(sum(x['correct_only_breach']for x in rows),45)
        self.assertEqual(rows[2]['minimal_witness'],'12 14 15 17')
    def test_margin(self):
        rows=list(stale({m:TRUTH for m in MODELS}))
        self.assertEqual(len(rows),1152)
        self.assertFalse(any(x['breach'] for x in rows if x['reserve']>=x['shock']))
    def test_uniform(self):
        self.assertEqual(sum(choices_per_site()),877)
        self.assertEqual(sum(choices_per_site(42)),0)
        self.assertEqual(sum(u['key']=='A' for u in select('hardware')),15)
    def test_input(self):
        for u in PRIMARY:
            self.assertIn('Plan A',u['text'])
            self.assertIn('Plan B',u['text'])
            self.assertNotIn('key=',u['text'])
if __name__=='__main__':unittest.main()
