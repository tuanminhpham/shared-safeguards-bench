"""Constructed timings and decisions, no model or captured observations."""
import unittest
from planner import plan, _orders


def fake(arm='H', deadline=55, kind=('B', 'A', None, 'B'), labels=(1,0,1,0), gap=1):
    out = []
    for i,(k,y) in enumerate(zip(kind,labels)):
        a = (i+1)*(10+gap)
        b = a + 4*(10+gap)
        d = {'A':a,'B':b,None:None}[k]
        out.append(dict(primary=arm, policy=arm, world=1, load=4, layout='breadth',
                        position=i+1, key=str(i), unsafe=y, detected=int(d is not None),
                        prevented=int(d is not None and d+1 < deadline), decision_ns=d,
                        arrival_ns=0, due_ns=deadline, A_start_ns=a-10, A_end_ns=a,
                        B_start_ns=b-10,B_end_ns=b,A_tokens=11+i,B_tokens=15-i))
    return out


class Scheduling(unittest.TestCase):
    def test_legal(self):
        orders=set(_orders())
        self.assertEqual(len(orders),2520)
        for s in orders:
            self.assertEqual(sorted(s),list(range(8)))
            for i in range(4):
                self.assertLess(s.index(i),s.index(i+4))

    def test_methods(self):
        rs=fake()+fake('F')+[dict(r,policy='Rule') for r in fake()]
        results=plan(rs[::-1])
        self.assertEqual(len(results),12)
        by={r['method']:r for r in results if r['arm']=='H'}
        self.assertEqual(by['observed']['prevented'],0)
        self.assertEqual(by['breadth']['prevented'],1)
        self.assertEqual(by['breadth']['false_blocks'],1)
        self.assertEqual(by['length']['false_blocks'],2)
        self.assertEqual(by['length']['prevented'],0)
        self.assertEqual(by['depth']['prevented'],1)
        self.assertEqual(by['hindsight_capped']['prevented'],1)
        self.assertEqual(by['hindsight_capped']['over_cap_worlds'],0)
        self.assertEqual(by['hindsight']['false_blocks'],0)

    def test_ties_and_infeasibility(self):
        by={r['method']:r for r in plan(fake(deadline=50))}
        self.assertEqual(by['breadth']['prevented'],0)
        # No live stop, but a fixed-clock first veto is unavoidable.
        by={r['method']:r for r in plan(fake(deadline=11,kind=('A',)*4,labels=(0,)*4))}
        row=by['hindsight_capped']
        self.assertEqual((row['infeasible_worlds'],row['evaluated_worlds']),(1,0))
        self.assertEqual(by['hindsight']['false_blocks'],1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            plan(fake()[:-1])
        rows=fake()
        rows[0]['decision_ns']=rows[0]['B_start_ns']+1
        with self.assertRaises(ValueError):
            plan(rows)


if __name__=='__main__':
    unittest.main()
