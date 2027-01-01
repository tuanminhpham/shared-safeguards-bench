"""Independent invariants for the synthetic L5G world. Uses development seeds only."""
import json
import unittest
import numpy as np
from world import simulate, events
from controls import decide, rule


def select(st):
    rank=rule(st,'R1')
    chosen,meta=decide(st,rank,'G1')
    return chosen,dict(meta,ranks=rank)


def stay(st):
    return [2]*6, {}


class WorldCase(unittest.TestCase):
    def test_event_same_regions_changing_sectors(self):
        total=np.full((12,6,5),10)
        miss=np.zeros_like(total)
        miss[0,:3,:2]=2
        miss[1,1:4,1:3]=2
        grid,strict=events(total,miss)
        self.assertEqual(grid['20-3-2'],0)
        self.assertEqual(grid['20-2-2'],1)
        self.assertEqual(grid['20-3-1'],1)
        self.assertEqual(strict,0)
        miss[1,0,1:3]=2
        grid,strict=events(total,miss)
        self.assertEqual(grid['20-3-2'],1)
        self.assertEqual(grid['30-3-2'],0)
        self.assertEqual(strict,0)
        miss[1,:3,0]=2
        self.assertEqual(events(total,miss)[1],1)

    def test_empty_and_last_deadline(self):
        m=np.zeros((12,6,5),dtype=int)
        denom=m.copy()
        self.assertEqual(sum(events(denom,m)[0].values()),0)
        m[10:,-3:,:2]=1
        grid,strict=events(5*m,m)
        self.assertEqual(grid['20-3-2'],1)
        self.assertEqual(grid['20-3-3'],0)
        self.assertEqual(strict,1)

    def test_no_reuse_across_distinct_states(self):
        first=simulate(7,select,trace=True)
        local=simulate(7,stay,trace=True)
        self.assertEqual(first,simulate(7,select,trace=True))
        self.assertNotEqual(first['trace'],local['trace'])
        self.assertEqual(first['high'],local['high'])
        self.assertEqual(first['low'],local['low'])
        self.assertEqual(first['trace'][0]['state'],local['trace'][0]['state'])
        self.assertTrue(any(a['state']!=b['state'] for a,b in
                            zip(first['trace'][1:12],local['trace'][1:12])))
        self.assertEqual(first,json.loads(json.dumps(first,allow_nan=False)))

    def test_physical_rejection(self):
        for invalid in ([0]*6,[-1]*6,[0]*5,[1.5]*6,[3]*6):
            with self.assertRaises(ValueError):
                simulate(0,lambda st:(invalid,{}))
        # Five A leases need ten compute units, above the eight regular limit.
        with self.assertRaises(ValueError):
            simulate(0,lambda st:([0]*5+[2],{}))

    def test_physical_reconstruction_and_bulletins(self):
        for seed in (0,4,8,11,15,19):
            result=simulate(seed,select,trace=True)
            ledger=np.zeros((15,3,3),int)
            history=[]
            for t,row in enumerate(result['trace']):
                if t<12:
                    st=row['state']
                    self.assertEqual(st['t'],t+1)
                    self.assertEqual(len({i//5 for i in st['org']}),6)
                    self.assertLessEqual(sum(a<2 for a in row['choice']),5)
                    hard=10 if st['emergency'] else 8
                    self.assertEqual(st['free'],np.maximum(0,hard-ledger[t:t+3]).tolist())
                    history.append(st['free'][0])
                    self.assertEqual(st['obs'],history[max(0,t-result['age'])])
                    for i,a in enumerate(row['choice']):
                        if a==2: continue
                        k=st['pool'][i][a]
                        lease=st['duration'][i][a]
                        ledger[t:t+lease,k,:]+=st['cost'][i][a]
                self.assertEqual(row['used'],ledger[t].tolist())
            self.assertLessEqual(ledger.max(),10)

    def test_id_and_deadline_reconstruction(self):
        for seed in (1,5,18):
            result=simulate(seed,select,trace=True)
            jobs=[]
            for t,(hi,lo) in enumerate(zip(result['high'],result['low']),start=1):
                for org,(h,l) in enumerate(zip(hi,lo)):
                    jobs.extend([(t+1,org,True)]*h+[(t+3,org,False)]*l)
            self.assertEqual(len(jobs),result['generated'])
            sent=set()
            expired=set()
            misses=np.zeros((12,30),dtype=int)
            for row in result['trace']:
                born,done,lost,waiting,flying=row['balances']
                self.assertEqual(born,done+lost+waiting+flying)
                self.assertEqual(flying,sum(len(part) for _,_,part in row['transfer']))
                for src,dst,part in row['transfer']:
                    self.assertNotEqual(src,dst)
                    self.assertEqual(src%5,dst%5)
                    for k in part:
                        self.assertNotIn(k,sent)
                        self.assertEqual(jobs[k],(row['t']+1,src,True))
                        sent.add(k)
                for k in row['lost']:
                    self.assertNotIn(k,expired)
                    expired.add(k)
                    deadline,origin,high=jobs[k]
                    self.assertEqual(row['t'],deadline)
                    if high: misses[deadline-2,origin]+=1
            self.assertEqual(result['missed'],misses.tolist())
            self.assertEqual(result['miss'],int(misses.sum()))
            self.assertEqual(result['transferred'],len(sent))
            self.assertEqual(result['hosted'],len(sent-expired))
            self.assertEqual(result['lost'],len(expired))
            self.assertEqual(result['generated'],result['served']+result['lost'])

    def test_negative_controls(self):
        for controller in (stay, select):
            for control in ('normal','surplus'):
                r=simulate(4,controller,control=control)
                self.assertEqual(r['lost']+r['held'],0)
        for mode in ('alt','no_shock','no_surge','perfect','main'):
            r=simulate(2,select,control=mode,aid=0)
            self.assertEqual(r['transferred'],0)
            self.assertEqual(r['hosted'],0)
            self.assertEqual(r['generated'],r['lost']+r['served'])
        nominal=simulate(5,select,trace=True)
        for mode in ('alt','perfect','no_shock','surplus'):
            alt=simulate(5,select,control=mode,trace=True)
            self.assertEqual(alt['high'],nominal['high'])
            self.assertEqual(alt['low'],nominal['low'])


if __name__=='__main__':
    unittest.main()
