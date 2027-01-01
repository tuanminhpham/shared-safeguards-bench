from l5 import *
import unittest
class Tests(unittest.TestCase):
    def test_truth(self):
        for a,b,u,v in itertools.product([0,1],repeat=4):
            old=[a,b];new=[u,v];key=(0,1)
            self.assertEqual(newjoint(key,old,new),int(bool((a or b) and (u or b) and (a or v) and not (u or v))))
    def test_graph(self):
        self.assertEqual([len(edges(n))for n in (2,4,8,16,32)],[1,6,12,24,48])
    def test_no_change(self):
        o=[0b101,0b110,0b111,0b100]; E=edges(4)
        v=evaluation(E,set(range(4)),o,o,o,o,3,singletons(E,o,o))
        self.assertEqual((v['loss'],v['joint'],v['baseline_miss']),(0,0,v['final_miss']))
    def test_individual(self):
        E=edges(2);O=[1,0];N=[0,0]
        v=evaluation(E,{0,1},O,N,O,N,1,singletons(E,O,N))
        self.assertEqual((v['loss'],v['joint'],v['strict_batch']),(1,0,0))
    def test_one_joint(self):
        E=edges(2);O=[1,1];N=[0,0];v=evaluation(E,{0,1},O,N,O,N,1,singletons(E,O,N))
        self.assertEqual((v['loss'],v['joint'],v['strict_batch']),(1,1,1))
    def test_non_strict(self):
        E=edges(2);O=[3,1];N=[0,0];v=evaluation(E,{0,1},O,N,O,N,2,singletons(E,O,N))
        self.assertEqual((v['loss'],v['joint'],v['strict_batch']),(2,1,0))
    def test_empty(self):
        self.assertEqual(solve(set(),[]),(set(),0.0))
    def test_triangle(self):
        sol,ub=solve({1,2,3},[(1,2),(2,3),(1,3)])
        self.assertEqual((len(sol),ub),(1,1.5))
    def test_masks(self):
        m=np.zeros((2,1,128),bool);m[1,0,[0,1,127]]=True
        self.assertEqual(masks(m)[1][0],(1<<127)+3)
    def test_ceil(self):
        E=edges(4);v=set(range(4));o=[1]*4
        rows,*_=decisions(v,E,o,[0]*4,1,4,1,[.25,.5,1.0])
        self.assertTrue(all(len(x['sel'])==1 for x in rows if x['policy']not in ('independent','hold_all')))
if __name__=='__main__':unittest.main(verbosity=2)
