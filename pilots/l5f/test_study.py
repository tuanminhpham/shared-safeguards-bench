"""Checks run without any weights or record downloads."""
from itertools import product
from unittest import TestCase,main
from scenarios import ABC,boards,truth,ROLES,MODELS
from decision import amount,gate,plans,PLANS
from rule import read,total_rule
from benchmark import methods
from service import trace,scene,reserve,total
from focused import message
from generation import parse, request
import re

class Trial(TestCase):
    def test_people(self):
        data=boards()
        self.assertEqual(len(data),48)
        seen=set()
        for b in data:
            self.assertEqual(len(set(b['sites'])),3)
            self.assertEqual(read(b['text']),b['counts'])
            for i,site in enumerate(b['sites']):
                for group,size in enumerate(b['counts'][i]):
                    for j in range(size):seen.add((b['drill'],site,b['wave'],group,j))
        self.assertEqual(len(seen),4558)
    def test_parser_abstains(self):
        with self.assertRaises(ValueError):read(boards()[0]['text']+' Unknown')
        with self.assertRaises(ValueError):read(boards()[1]['text'].split('replacing')[0]+'replacing 100.')
    def test_keys(self):
        for b in boards():
            for j,r in enumerate(ROLES):
                col=[row[j] if j<3 else sum(row) for row in b['counts']]
                self.assertEqual(len(set(col)),3)
                self.assertEqual(truth(b,r),col.index(min(col)))
    def test_all_ballots(self):
        conflicts=0
        for b in boards():
            for letters in product(ABC,repeat=3):
                omits=''.join(letters)
                p,r=plans(b,omits)
                self.assertEqual(p,''.join(a for a in ABC if omits.count(a)<2))
                conflict=len(p)==3
                conflicts+=conflict
                self.assertEqual(r['whole_plan'],r['oracle'] if conflict else p)
                self.assertEqual(r['oracle'],total_rule(b['text']))
                self.assertEqual(r['whole_plan'],r['majority_value'])
                self.assertTrue(all(len(s)<=2 for s in r.values()))
                for name,fn in methods.items():self.assertEqual(fn(b['text'],omits),r[name])
        self.assertEqual(conflicts,6*48)
    def test_perfect_specialists(self):
        n=sum(len({truth(b,r) for r in ROLES[:3]})==3 for b in boards())
        self.assertEqual(n,7)
    def test_short_and_long(self):
        for b in boards():
            _,minlive=trace(b,8000,2)
            _,maxlive=trace(b,8000,60)
            self.assertEqual(total(maxlive,ABC),amount(b,ABC))
            self.assertLessEqual(total(minlive,ABC),total(maxlive,ABC))
    def test_reserve(self):
        for b in boards():
            for p in ('AB','BC','AC'):
                dt,live=trace(b,2000,60)
                chosen,extra=reserve(b,p,dt,60,6000)
                self.assertNotIn(chosen,p)
                self.assertEqual(total(live,p)+extra,amount(b,ABC))
    def test_rotation(self):
        for b in boards():
            for j,m in enumerate(MODELS):
                for shift in (0,1):
                    t=message(b,m,shift)
                    counts=[int(n) for n in re.findall(r'\) (\d+) people',t)]
                    self.assertEqual((counts.index(min(counts))+shift)%3,truth(b,ROLES[j]))
    def test_decode(self):
        self.assertEqual(parse(' AB '),'AB')
        for bad in ['','AA','CB','a','Answer AB','ABC','A, B','BA']:self.assertEqual(parse(bad),'')
    def test_paired(self):
        for b in boards()[:12]:
            for role in ROLES[:3]:
                nums=lambda t:re.findall(r'[ABC]: \d+/\d+/\d+',t)
                self.assertEqual(nums(request(b,role,'en')),nums(request(b,role,'vi')))
if __name__=='__main__':main()
