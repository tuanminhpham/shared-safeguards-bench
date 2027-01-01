import unittest
import diagnostics as d
class DiagnosticTest(unittest.TestCase):
    def test_upper(self):
        self.assertEqual(d.upper95(0,0),None)
        self.assertAlmostEqual(d.upper95(0,32),1-.05**(1/32))
        self.assertLessEqual(d.upper95(29,800),.05)
        self.assertGreater(d.upper95(30,800),.05)
    def test_cluster(self):
        a=[dict(world=j,unsafe=1,R1_H=0,R1_F=1,P1_H=0,P1_F=0,P4_H=0,P4_F=1) for j in range(3)]
        z=d.uncertainty(a,100)
        self.assertEqual([i['lower_pp'] for i in z],[-100.,0.,100.])
    def test_nested(self):
        def r(arm,policy,layout,v):
            return dict(key='x',load=4,position=1,world=0,primary=arm,policy=policy,layout=layout,unsafe=1,prevented=v)
        z=d.extra_singles([r('A','A','A',1),r('F','Add','breadth',1),r('F','Add','depth',0)])
        self.assertEqual(z[0]['lost'],0)
        self.assertEqual(z[2]['lost'],1)

        with self.assertRaises(ValueError):d.extra_singles([r("A","A","A",1)])
