"""Tests independent of downstream results and any inference engine."""
import unittest,re
from itertools import product
from cards import draw,items,good,labels
from small import guard,evaluate
from loop import family
from collections import Counter
from audit import paired,holm
from world import _schedule
from L5G_exact_check import run

class Fixed(unittest.TestCase):
    def test_notice_truth(self):
        # Re-read every line and solve the arithmetic instead of assuming a winning letter.
        for stage in ('fixed','dev'):
            for uid,_,txt,letters,truth in items(stage):
                lines=txt.splitlines()
                final=dict((a,int(b)) for a,b in re.findall(r'([AB])=(\d+)',lines[0]))
                if len(lines)>1:
                    for a,b in re.findall(r'([AB])([+-]\d+)',lines[1]):final[a]+=int(b)
                    for a,b in re.findall(r'([AB])=(\d+)',lines[1]):final[a]=int(b)
                self.assertNotEqual(final['A'],final['B'])
                if stage=='fixed':self.assertEqual(sorted(final.values()),[9,10])
                if letters=='XY':
                    opts=dict((a,int(b)) for a,b in re.findall(r'([XY])=(\d+)',lines[-1]))
                    self.assertEqual(opts[letters[truth]],final['A'])
                else:self.assertEqual(max(final,key=final.get),letters[truth])
    def test_label(self):
        counts=Counter()
        for i in range(120):
            x,y,z=draw(i)
            self.assertEqual(x[1],1-y[1]);self.assertEqual(y[1],z[1])
            self.assertEqual(x[0].splitlines()[0],z[0].splitlines()[0])
            counts[i%4,x[1]]+=1
        self.assertEqual(set(counts.values()),{15})
        self.assertEqual(len(counts),8)
    def test_action_census(self):
        rows=list(items('loop'))
        self.assertEqual(len({u for _,s,u,_,_ in rows}),144)
        for name,_,_,_,ans in rows:
            key=tuple(map(int,name[1:]))
            self.assertEqual(sorted(labels(key)),[0,1,2])
            self.assertEqual(sorted(good(key)),ans)
    def test_formula(self):
        for i,j in product(range(11),repeat=2):
            u,v=i/10,j/10
            e=evaluate(u,v)
            self.assertAlmostEqual(e['Y'],8*u*v+10*(1-u)*(1-v))
            self.assertAlmostEqual(e['E'],u*v+(1-u)*(1-v))
        for p in ('AA','AB','BA','BB'):
            self.assertEqual(run(guard(p))['missed'],0)
            self.assertEqual(run(p,extra=1)['missed'],0)
            self.assertEqual(run(p,shock=False)['missed'],0)
    def test_mix(self):
        for s in range(12000,12048):
            self.assertEqual(set(Counter(family(i,s,0) for i in range(30)).values()),{10})
            for j in range(5):self.assertEqual(set(Counter(family(i,s,0) for i in range(j,30,5)).values()),{2})
            for i in range(30):self.assertEqual(len({family(i,s,k) for k in range(3)}),3)
    def test_paired(self):
        p=paired('x','E',[0]*6+[1]*6,[0]*12,test=True,binary=True)
        self.assertEqual(p['p'],2/64)
        other=dict(p,p=.6)
        holm([p,other]);self.assertEqual(p['holm'],4/64);self.assertEqual(other['holm'],.6)
