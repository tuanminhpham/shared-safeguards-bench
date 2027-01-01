"""Independent scalar oracle and gate regressions. No model files needed."""
import itertools
import json
import unittest
import numpy as np

from cards import good
from controls import card_order, decide, rule, r3_scores


def example(seed):
    r = np.random.default_rng(seed)
    due = r.integers(0, 13, size=6)
    urgent = due + r.integers(3, 20, size=6)
    org = np.arange(6)*5 + r.integers(0, 5, size=6)
    return dict(seed=seed, t=5, base=r.integers(2, 12, size=6), due=due,
                urgent=urgent, jobs=urgent+r.integers(0, 10, size=6),
                extra=np.tile([6, 5, 0], (6, 1)), org=org,
                duration=np.tile([1+seed%3, 1+seed%3, 1], (6, 1)),
                obs=np.full((3, 3), 8), free=r.integers(2, 11, size=(3, 3, 3)),
                pool=np.array([[0, 1+i%2, -1] for i in org]),
                cost=np.tile([[2, 1, 1], [1, 2, 1], [0, 0, 0]], (6, 1, 1)))


def scalar(b, ranks, gate):
    values = []
    for ix, acts in enumerate(itertools.product(range(3), repeat=6)):
        n = 6-acts.count(2)
        if gate != 'G0' and n > 5:
            continue
        free = b['free'].tolist()
        floor = penalty = dev = 0
        for i, a in enumerate(acts):
            dev += list(ranks[i]).index(a)
            current = b['base'][i]+b['extra'][i,a]
            floor += max(0, (3*b['due'][i]+4)//5 - current)
            penalty += max(0, b['due'][i] - current)
            if a == 2:
                continue
            for k in range(b['duration'][i,a]):
                for j in range(3):
                    free[k][b['pool'][i,a]][j] -= int(b['cost'][i,a,j])
        if any(min(v)<0 for slot in free for v in slot):
            continue
        tie = (397*ix+179*b['seed']+353*b['t']) % 729
        if gate in ('G0', 'G1'):
            key = (dev, penalty, tie) if gate == 'G0' else (floor, penalty, dev, tie)
            key = (-1,) if dev == 0 else key
            values.append((key, acts))
            continue
        costs, shortfalls = [], []
        worst = 0
        for k, orders in enumerate(((0,0,0), (2,1,1), (3,2,1))):
            current_cost = 0
            for i,a in enumerate(acts):
                new = int(b['urgent'][i]-b['due'][i])
                future = (4, max(new,4), max(new,4)+2)[k]
                overdue = int(b['due'][i])
                loss = 0
                for slot, incoming in enumerate((new, future, future)):
                    available = int(b['base'][i])
                    if slot < b['duration'][i,a]:
                        available += int(b['extra'][i,a])
                    done = min(overdue, available)
                    loss += overdue - done
                    overdue = incoming - min(incoming, available-done)
                current_cost += 4*loss+overdue
                worst = max(worst,4*loss+overdue)
            unmet = 0
            for slot in free[1:]:
                for j, request in enumerate(orders):
                    quantity = slot[j][:]
                    unit = (2,1,1) if j == 0 else (1,2,1)
                    for _ in range(request):
                        if min(x-y for x,y in zip(quantity,unit)) < 0:
                            unmet += 1
                        else:
                            quantity = [x-y for x,y in zip(quantity,unit)]
            shortfalls.append(unmet)
            costs.append(current_cost+4*unmet)
        risk = sum(costs)+costs[1]+max(costs)
        key = [floor] + ([max(shortfalls)] if gate == 'G2R' else [])
        key += [risk, worst, n] + ([dev] if gate != 'G3' else []) + [tie]
        values.append((tuple(key), acts))
    return min(values), len(values)


class GateTests(unittest.TestCase):
    def test_independent_scalar(self):
        for seed in range(3):
            b = example(seed)
            orders = rule(b, 'R1')
            for gate in ('G0','G1','G2','G2R','G3'):
                with self.subTest(seed=seed,gate=gate):
                    (value, acts), count = scalar(b, orders, gate)
                    out, diag = decide(b, orders, gate)
                    self.assertEqual(tuple(out), acts)
                    self.assertEqual(diag['feasible_count'],count)
                    self.assertEqual(diag['objective'], [0] if value==(-1,) else list(value))
                    self.assertEqual(diag['certificate_gap'],0)
                    json.dumps(diag, allow_nan=False)

    def test_g3_independent_of_ballots(self):
        b = example(199)
        expected, certificate = decide(b, None, 'G3')
        for r in ('R1','R2','R3','PRE'):
            chosen, info = decide(b, rule(b, r), 'G3')
            self.assertEqual(certificate, info)
            np.testing.assert_array_equal(chosen,expected)

    def test_reject_invalid_ballots(self):
        with self.assertRaises(ValueError):
            decide(example(7),np.zeros((6,3),dtype=int),'G1')

    def test_commitment_next_round(self):
        b = example(1)
        b['free'][:] = 10
        b['free'][1,:,2] = 0
        orders = np.tile([0,1,2],(6,1))
        for gate in ('G0','G1','G2','G2R','G3'):
            actions, diag = decide(b, orders, gate)
            self.assertEqual(diag['feasible_count'],1)
            self.assertTrue((actions == 2).all())

    def test_feasible_top_respected(self):
        b = example(3)
        b['free'][:] = 10
        orders = np.tile([2,0,1],(6,1))
        orders[0] = [0,1,2]
        for gate in ('G0','G1'):
            actions, diag = decide(b, orders, gate)
            self.assertTrue(diag['accept_top'])
            np.testing.assert_array_equal(actions,orders[:,0])

    def test_constructed_g1_floor(self):
        # A stale recommendation of Local at the sixth site, a conflict at P.
        # The floor rescues expiring work here. This is a designed unit case.
        b = example(3)
        b['base'][:] = 5
        b['due'][:] = [0,0,0,0,0,10]
        b['urgent'] = b['due']+3
        b['free'][:] = 10
        b['free'][:,0,0] = 8
        orders = np.tile([0,1,2],(6,1))
        orders[-1] = [2,0,1]
        deficit = []
        for gate in ('G0','G1'):
            actions, info = decide(b, orders, gate)
            self.assertFalse(info['top_feasible'])
            deficit.append(max(0, 5-b['extra'][5,actions[5]]))
        self.assertEqual(deficit, [5,0])

    def test_cards_and_assignment(self):
        for key in itertools.product(range(4),range(2),range(2),range(1,4),range(3)):
            card = key[:4]
            self.assertIn(card_order(card,'R1')[0],good(key))
            self.assertEqual(max(r3_scores(card)), r3_scores(card)[card_order(card,'R3')[0]])
            for name in ('R1','R2','R3','PRE'):
                self.assertEqual(sorted(card_order(card,name)),[0,1,2])
        pools = [0 if card_order((3,1,1,2),'PRE',o)[0]==0 else 1+o%2 for o in range(30)]
        self.assertEqual([pools.count(j) for j in range(3)],[10]*3)


if __name__ == '__main__':
    unittest.main()
