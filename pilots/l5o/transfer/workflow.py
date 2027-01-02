"""Execute O5-B, preserving numerical summaries and a per-wave receipt ledger."""
from adapter import (ARMS,ROOT,validate,dump,evaluate,decisions,rates,summary,
                     consume,grid,schedule,check)
import csv
import hashlib
import multiprocessing as mp
from pathlib import Path
import sys
import tempfile
import unittest

class Workflow(unittest.TestCase):
    def test_a_profile_and_ledger_contract(self):
        rows=[dict(form='0',model='all',a=a,z=z,risk=.5)
              for a in range(90,100) for z in range(-1,10)]
        for invalid in (rows[1:],rows+rows[:1],[dict(rows[0],risk=float('nan'))]+rows[1:]):
            with self.assertRaises(ValueError):
                grid(invalid)
        keys=[(j,90,1) for j in range(30)]
        with self.assertRaises(ValueError):
            schedule(keys[:29],'old',grid(rows))
        with self.assertRaises(ValueError):
            schedule(keys[:-1]+keys[:1],'new',grid(rows))

    def test_b_real_process(self):
        validate()
        with source.open() as f:
            table=grid(csv.DictReader(f))
        output.mkdir(exist_ok=True,parents=True)
        self.assertFalse(list(output.iterdir()),'Use an empty output directory')
        tables={s:[] for s in ['selection','decisions','rates','summary','wave_receipts']}
        digest=hashlib.sha256()
        for k,v in sorted(table.items()):
            digest.update(f'{k[0]},{k[1]},{v.hex()}\n'.encode('ascii'))
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            ctx=mp.get_context('spawn')
            recv,child=ctx.Pipe()
            worker=ctx.Process(target=consume,args=(child,folder))
            worker.start()
            child.close()
            try:
                for v in (1,0):
                    info,records,keyed=evaluate(v,table,recv,folder)
                    self.assertEqual(len(keyed),len(records))
                    self.assertEqual(len(keyed),info['episodes']*len(ARMS)*6)
                    sel=rates(info,keyed)
                    gates=decisions(info,records)
                    self.assertEqual([r['arm'] for r in gates],list(ARMS))
                    self.assertEqual(info['source'],sum(info[k] for k in
                        ('reference_pool','unknown','insufficient','tail','used')))
                    self.assertTrue(all(r['B_missed']==0 for r in gates if r['arm'] in ('first','hold')))
                    self.assertEqual(gates[-1]['A_missed'],gates[1]['A_missed'])
                    self.assertEqual(gates[3]['valid'],gates[3]['done'])
                    tables['selection'].append(dict(info,eligible=len(sel),grid_sha256=digest.hexdigest()))
                    tables['decisions'].extend(gates)
                    tables['rates'].extend(sel)
                    tables['summary'].extend(summary(sel))
                    tables['wave_receipts'].extend(records)
                    print('Evaluated',info['release'],len(records)*2,'consumer decisions')
            finally:
                recv.send(None)
                worker.join(15)
                if worker.is_alive():
                    worker.terminate()
                    worker.join()
            self.assertEqual(worker.exitcode,0)
            self.assertFalse(list(folder.iterdir()))
        for name,rows in tables.items():
            dump(output/(name+'.csv'),rows)

if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('python3 -B workflow.py PROFILES_CSV EMPTY_RESULT_DIRECTORY')
    source=Path(sys.argv[1]).resolve()
    output=Path(sys.argv[2]).resolve()
    unittest.main(argv=[sys.argv[0]],verbosity=2)
