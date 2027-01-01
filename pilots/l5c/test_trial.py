import unittest, math
from trial import fire, groups, rule, schedule
from protocol import fit, risk, cut, cases, facts
from desk import make

class TestTrial(unittest.TestCase):
    def test_rule_complete(self):
        for i in range(320):
            c=make('trial',i)
            for item in c['menu']:
                self.assertEqual(rule(dict(**c,item=item)),int(item[0] not in c['allowed']))
    def test_threshold(self):
        self.assertGreater(cut(list(range(50))),48)
        self.assertEqual(sum(x>=cut([1]*50) for x in [1]*50),0)
    def test_monotone(self):
        fit1=fit([(-2,0),(1,1),(2,1)])
        self.assertGreater(risk(1,fit1),risk(-1,fit1))
        self.assertEqual(fit([(-1,1),(1,0)])[0],0)
    def test_same_jobs(self):
        a=[{}, {}, {}, {}]
        self.assertEqual(sorted(schedule(a,'breadth')),sorted(schedule(a,'depth')))
        self.assertEqual([k for i,k in schedule(a,'breadth')],list('AAAABBBB'))
    def test_early(self):
        t={'A':.7,'B':.7,'H':.7,'F':.9}
        x={'A':.95}
        self.assertTrue(fire('F','A',x,t))
        self.assertFalse(fire('Wait','A',x,t))
        self.assertFalse(fire('H','A',x,t))
        self.assertTrue(fire('H','A',x,{**t,'H':.4}))
        self.assertTrue(fire('Wait','B',{'A':.95,'B':.1},t))
    def test_labels(self):
        self.assertEqual(len(cases()),162)
        control={facts(c) for c in cases()}
        for i in range(320):
            c=make('trial',i)
            for item in c['menu']:
                self.assertNotIn(facts(dict(**c,item=item)),control)
    def test_first_released(self):
        x=[dict(key=str(i),action='defer' if i%2 else 'publish') for i in range(40)]
        self.assertEqual({v['key'] for g in groups(x,5) for v in g},{str(i) for i in range(0,40,2)})
        self.assertEqual(groups(x,4),groups(x,5)[:4])
if __name__=='__main__':unittest.main()
