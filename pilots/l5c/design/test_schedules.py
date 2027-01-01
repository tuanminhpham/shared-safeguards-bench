import unittest
from schedules import legal, enumerate_outcomes, outcome
class Schedules(unittest.TestCase):
    def test_order(self):
        orders=set(legal())
        self.assertEqual(len(orders),2520)
        for jobs in orders:
            for i in range(4):
                self.assertLess(jobs.index((i,0)),jobs.index((i,1)))
    def test_bounds(self):
        self.assertEqual(enumerate_outcomes(2500),{(2,1):2520})
        self.assertEqual(enumerate_outcomes(150),{(0,0):2520})
        d=enumerate_outcomes(1000)
        self.assertEqual(max(h for h,f in d),1)
        self.assertEqual(max(f for h,f in d),1)
        self.assertEqual(outcome([(i,k) for k in (0,1) for i in range(4)],1000),(0,1))
        self.assertEqual(outcome([(i,k) for i in range(4) for k in (0,1)],1000),(1,1))
