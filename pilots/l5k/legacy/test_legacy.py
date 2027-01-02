"""Independent finite checks for the three-voter binary replay."""
import itertools
import unittest
from collections import Counter

from replay import ROOT, load, per_ticket, render, summaries


class ParityChecks(unittest.TestCase):
    def test_all_response_maps(self):
        # Directly enumerate all eight triples for every possible response function.
        for responses in itertools.product(('AA','AB','BA','BB'),repeat=3):
            for truth in ('A','B'):
                counts = [Counter(),Counter()]
                for bits in itertools.product((0,1),repeat=3):
                    expected = [truth if b==0 else ('B' if truth=='A' else 'A') for b in bits]
                    wrong = sum(r[b]!=a for r,b,a in zip(responses,bits,expected))
                    counts[sum(bits)%2][wrong]+=1
                brute = tuple(tuple(c[k] for k in range(4)) for c in counts)
                self.assertEqual(per_ticket(responses,truth),brute)

    def test_l5e_64(self):
        row = next(r for r in load() if r['study']=='L5E' and r['ticket']=='64')
        choices = tuple(row[m] for m in ('4i','Phi','SmolLM2'))
        self.assertEqual(choices,('BB','AA','AA'))
        self.assertEqual(row['correct_order0'],'A')
        self.assertEqual(per_ticket(choices,'A'),((0,3,0,1),(1,0,3,0)))

    def test_totals(self):
        rows=list(summaries())
        self.assertEqual(len(rows),5)
        self.assertEqual(sum(r['pair_checks'] for r in rows),1512)
        fields=('unanimous','referred','even_majority_wrong','odd_majority_wrong',
                'even_unanimous_wrong','odd_unanimous_wrong','lower','upper')
        expected=[(30,66,30,40,11,6,5,12),
                  (120,360,222,234,57,51,11,97),
                  (120,360,212,206,43,46,15,74),
                  (120,360,224,218,49,52,12,89),
                  (120,360,208,210,45,44,15,74)]
        self.assertEqual([tuple(r[k] for k in fields) for r in rows],expected)
        self.assertEqual(render(),(ROOT/'summary.csv').read_bytes())

    def test_no_coupling_effect_for_stable_choices(self):
        # Each model swaps its letter to preserve its physical action.
        for answers in itertools.product(('AB','BA'),repeat=3):
            e,o=per_ticket(answers,'A')
            self.assertEqual(e,o)


if __name__=='__main__':
    unittest.main()
