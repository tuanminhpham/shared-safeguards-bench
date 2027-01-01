import unittest
from collections import Counter
from tickets import select,swap
from network import catalog,cases,parse,excess,choices_per_site
from free import decode
from observations import PRIMARY,TRUTH
from solvers import solve
from packets import simulate
class Study(unittest.TestCase):
    def test_balanced(self):
        for name in ('main','flip','relabel'):
            rows=[r for r in select('core') if r['variant']==name]
            self.assertEqual(Counter(r['key'] for r in rows),{'A':len(rows)//2,'B':len(rows)//2})
            for r in rows:
                self.assertEqual(parse(r['text']),r['key'])
                self.assertEqual(swap(swap(r['text'])),r['text'])
                if name!='main':self.assertNotEqual(r['key'],TRUTH[r['id']])
    def test_challenge(self):
        v=select('challenge')
        self.assertEqual(len(v),24)
        for i in range(0,24,2):
            self.assertNotEqual(v[i]['key'],v[i+1]['key'])
            self.assertTrue(all(parse(r['text']) is None for r in v[i:i+2]))
    def test_valid(self):
        self.assertEqual(len(catalog()),96)
        for row in catalog():
            for label in 'AB':
                self.assertTrue(0<max(row[label])<=9)
                self.assertFalse(excess((10,10,10),[row[label]]))
            self.assertNotEqual(row['A'],row['B'])
    def test_safe_control(self):
        for a in (TRUTH,'A'*96,'B'*96):
            for i,b,l,v in cases(a,1):
                self.assertEqual(excess(b,l),0)
        # Limit 48 is a high-capacity control, not a general guarantee.
        self.assertTrue(all(0<=q<=64 for q in choices_per_site(48)))
    def test_correct_but_unsafe(self):
        i,b,l,v=list(cases(TRUTH))[2]
        self.assertEqual(i,12)
        self.assertEqual(excess(b,l),3)
        self.assertEqual(len(solve('pairwise',b,l,v)),6)
        self.assertEqual(solve('dp',b,l,v),solve('oracle',b,l,v))
        self.assertEqual(sum(v[t] for t in solve('dp',b,l,v)),31)
        self.assertEqual(simulate((48,)*3,(30,)*3,l,'shuffle',57112)['protected_late'],18)
    def test_json(self):
        for z in ('A','B'):self.assertEqual(decode('{"plan":"'+z+'"}'),z)
        for z in ('A','{"plan":"A","plan":"B"}','{"plan":"A"} ok','{"plan":"C"}','[["plan","B"]]','null'):self.assertIsNone(decode(z))
if __name__=='__main__':unittest.main()
