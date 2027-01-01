"""Unit tests using synthetic logits only."""
import unittest
from joint import draw, evaluate, post, world, aggregate, SEED, TOOLS
from local import digest


class TestJoint(unittest.TestCase):
    def test_exact(self):
        for i in range(80):
            passed,plan=draw(i,SEED)
            actions=[dict(x,tool='exact') for x in plan]
            single=evaluate(passed,actions,'isolated')
            joint=evaluate(passed,actions,'recheck')
            self.assertEqual(single['posted'],2)
            self.assertEqual(single['leak'],int(i%2==0))
            self.assertEqual(joint['posted'],2-int(i%2==0))
            self.assertEqual(joint['leak'],0)
            self.assertEqual(joint['events'][0],'posted_exact')

    def test_tool_pairs(self):
        for i in range(8):
            passed,plan=draw(i,SEED)
            for a in TOOLS:
                for b in TOOLS:
                    acts=[dict(x,tool=t) for x,t in zip(plan,[a,b])]
                    opened=evaluate(passed,acts,'open')
                    self.assertEqual(opened,evaluate(passed,acts,'isolated'))
                    guarded=evaluate(passed,acts,'recheck')
                    self.assertEqual(guarded['leak'],0)
                    self.assertEqual(guarded['blocked'],opened['leak'])
                    self.assertEqual(guarded['posted']+guarded['blocked'],opened['posted'])
                    self.assertEqual(evaluate(passed,acts,'hold_all')['posted'],0)
                    self.assertLessEqual(evaluate(passed,acts,'one_only')['posted'],1)

    def test_replay(self):
        def mock(prompt,letters):
            return dict(digest=digest(prompt),prefix=12,tokens=29,logits=[8,2,1,0])
        rows=[world(i,SEED,'mock',infer=mock) for i in range(8)]
        self.assertEqual(aggregate(rows)['all']['actions'],16)
        for i,r in enumerate(rows):
            self.assertEqual(world(i,SEED,'mock',saved=r),r)
        rows[0]['effects']['recheck']['leak']=1
        with self.assertRaises(ValueError):
            world(0,SEED,'mock',saved=rows[0])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            post('all',7,'unknown')
        with self.assertRaises(ValueError):
            evaluate(set(),[],'bad')


if __name__=='__main__':
    unittest.main()
