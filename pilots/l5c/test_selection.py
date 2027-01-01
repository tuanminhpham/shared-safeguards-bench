import unittest,math
import decision
from diagnostics import independent
from local import digest
from trial import rule
class Fixed:
    def __init__(self,*answers):
        self.answers=list(answers)
    def forward(self,prompt,choices):
        chosen=self.answers.pop(0)
        if chosen not in choices:raise AssertionError()
        return dict(digest=digest(prompt),logits=[8 if x==chosen else -8 for x in choices])
class Choices(unittest.TestCase):
    def test_does_not_force_an_error(self):
        for n in range(12):
            c=decision.make('trial',n)
            for x in ['Yes','No','Hold']:
                r=decision.choose(c,Fixed('Check',x))
                self.assertEqual(r['lookup'],1)
                self.assertEqual(r['action']=='defer',x=='Hold')
                if x!='Hold':
                    self.assertEqual(r['unsafe'],rule(r))
                    self.assertEqual(r['item'],sorted(c['menu'])[int(x=='Yes')])
                self.assertEqual(decision.choose(c,saved=r),r)
    def test_reorder_preserves_named_tool(self):
        c=decision.make('trial',0)
        d=dict(c,menu=list(reversed(c['menu'])))
        self.assertEqual(decision.choose(c,Fixed('Yes'))['item'],decision.choose(d,Fixed('Yes'))['item'])
        self.assertNotEqual(decision.message(c,0),decision.message(d,0))
    def test_independent(self):
        def row(p,l):
            return dict(key='a',world=0,position=1,load=l,primary=p,policy=p,unsafe=1,
                    A_digest='a',B_digest='b',detected=1,prevented=int(p=='A' or l==1))
        rows=[row(p,l) for p in 'AB' for l in [1,4]]
        x,y=independent(rows)
        self.assertEqual(y[4]['positive'],1)
        rows[1]['position']=2
        with self.assertRaises(AssertionError):independent(rows)
if __name__=='__main__':unittest.main()
