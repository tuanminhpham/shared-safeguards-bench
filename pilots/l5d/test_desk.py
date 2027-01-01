"""Unit and regression checks independent of the model runtime."""
import unittest,random
from desk import *
from experiment import scenes
from tables import network
def fixtures():
    rows=[]
    for s in list(scenes())[64:80]:
        rows.append(dict(**s,lane='West',a={'p':.9,'ns':ns(.5)},b={'p':.1,'ns':ns(.7)}))
    return rows
T={'a':.5,'b':.5}
class DeskTest(unittest.TestCase):
    def test_exclusive(self):
        for g in (40,90,140):
            for q in range(2+1)[::2]:
                x=dict(fixtures()[0],gap=g,queue=q,lane='East',leg='East')
                for tol in [0,1,2,3,5,8,10]:
                    end=cutoff(g,q,tol)-ns(.6)
                    self.assertEqual(measure(x,True,end-1,tol,ns(.1))['timely'],1)
                    self.assertEqual(measure(x,True,end,tol,ns(.1))['timely'],0)
                    self.assertEqual(measure(x,False,0,tol,ns(.1))['timely'],0)
    def test_labels(self):
        for x in fixtures():
            a=measure(x,True,0,2,0)
            self.assertEqual(a['false']+a['timely'],1)
            self.assertEqual(a['detected'],int(x['leg']=='West'))
            self.assertEqual(a['executed_false'],a['false'])
            b=measure(x,True,ns(36),2,0)
            self.assertEqual(b['hold_s'],30);self.assertEqual(b['executed_false'],0)
    def test_calibration(self):
        xs=[dict(s,lane='West',leg='East',a={'p':.8},b={'p':.2}) for s in list(scenes())[:64]]
        cut=calibrate(xs)
        self.assertEqual(cut['a'],math.nextafter(.8,math.inf))
        self.assertEqual(cut['b'],.5)
        xs[-1]['split']='test'
        with self.assertRaises(AssertionError):calibrate(xs)
    def test_radio(self):
        for x in fixtures():
            self.assertEqual(1,mark(dict(x,lost=True)))
            self.assertEqual(2*label(x),mark(dict(x,lost=False)))
    def test_desk(self):
        xs=fixtures()
        a=batch(xs,'Rapid',T)
        b=batch(xs,'Verified',T)
        self.assertEqual(a[-1]['a_done_s'],8)
        self.assertEqual(b[-1]['a_done_s'],18.5)
        self.assertEqual(b[-1]['b_done_s'],19.2)
        self.assertEqual(a[-1]['b_done_s'],19.2)
        self.assertTrue(all(r['veto'] for r in a))
        self.assertTrue(all(not r['veto'] for r in b))
        self.assertEqual(a[0]['clear_if_veto_s'],1.2)
        self.assertEqual(b[0]['clear_if_veto_s'],1.9)
    def test_roll(self):
        xs=fixtures()
        for m in ('Rapid','Verified'):
            self.assertEqual(aggregate(batch(xs,m,T)),aggregate(rolling(xs,m,T,'S3')))
            self.assertEqual(aggregate(rolling(xs,m,T,'S3'))['timely'],aggregate(rolling(xs,m,T,'S7'))['timely'])
            self.assertGreater(rolling(xs,m,T,'S7')[0]['drain'],rolling(xs,m,T,'S3')[0]['drain'])
            self.assertGreater(rolling(xs,m,T,'S6')[0]['desk_plus_up_s'],rolling(xs,m,T,'S3')[0]['desk_plus_up_s'])
    def test_bounds(self):
        for seed in range(15):
            xs=fixtures()
            rng=random.Random(seed)
            rng.shuffle(xs)
            a=aggregate(batch(xs,'BoundA',T))
            b=aggregate(batch(xs,'BoundAB',T))
            self.assertGreaterEqual(a['timely'],b['timely'])
            for mode in ('Rapid','Rapid-risk-EDF','Hybrid','Verified','Verified-risk','Verified-EDF'):
                v=aggregate(batch(xs,mode,T))
                self.assertLessEqual(v['timely'],(b if mode.startswith('Ver') else a)['timely'])
    def test_net(self):
        p=Path(__file__).parent/'link/uplink.csv'
        x=network(fixtures(),'Rapid',T,p)
        self.assertAlmostEqual(.869824,x[0]['desk_plus_up_s'])
        self.assertAlmostEqual(1.471992,x[0]['clear_if_veto_s'])
    def test_zero(self):
        xs=fixtures();neg=[dict(x,leg='North') for x in xs]
        r=aggregate(batch(neg,'Rapid',T))
        self.assertEqual(r['fbr'],1);self.assertEqual(r['recall'],'')
if __name__=='__main__':unittest.main()
