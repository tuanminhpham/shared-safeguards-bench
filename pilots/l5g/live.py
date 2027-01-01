"""Fresh, sequential, warm online validation for L5G; no answer table.

Run: python -B live.py WEIGHTS NEW_OUTPUT_DIR
The two budgets are joint admission cutoffs. A non-preemptible native call may
finish late. Record the full overshoot and discard a late batch in its entirety.
"""
import argparse
import math
import os
import platform
from pathlib import Path
from time import perf_counter_ns as wall, process_time_ns as cpu

import numpy as np

from cards import DSYS, items, keyname, labels, observe, prompt
from controls import decide
from fetch import get, manifest
from local import append, digest, dump
from world import simulate

MODEL = '4i'
THREADS = 8
SEEDS = (9000, 9001, 9002)
WALL = 15_000_000_000
CPU = 120_000_000_000


def run(root, out, wait_g3=False):
    import llama_cpp as lc
    affinity = sorted(os.sched_getaffinity(0))[:THREADS]
    assert len(affinity) == THREADS
    os.sched_setaffinity(0, affinity)
    out.mkdir(exist_ok=True, parents=True)
    path = out / 'live.jsonl'
    if path.exists() or (out / 'live.json').exists():
        raise FileExistsError('Use a clean destination for live.json[l].')
    get(root, MODEL, True)
    catalog = {uid: (s, u, letters) for uid, s, u, letters, _ in items('loop')}
    t, c = wall(), cpu()
    m = lc.Llama(model_path=str(root/(MODEL + '.gguf')), seed=27081,
                 verbose=False, n_ctx=512, n_batch=512, n_ubatch=512,
                 n_threads=THREADS, n_threads_batch=THREADS, n_gpu_layers=0,
                 logits_all=False)
    init_wall, init_cpu = wall()-t, cpu()-c

    def enc(s):
        return m.tokenize(s.encode(), add_bos=False, special=True)

    # Stop strictly before the user header. No common user tokens reused.
    t, c = wall(), cpu()
    system = prompt(MODEL, DSYS, '').split('<|im_start|>user')[0]
    pre = enc(system)
    assert 0 < len(pre) < 512
    m.eval(pre)
    warm_wall, warm_cpu = wall()-t, cpu()-c
    info = dict(model=MODEL, weight=manifest()[MODEL][3], build=lc.llama_print_system_info().decode(),
                llama=lc.__version__, numpy=np.__version__, python=platform.python_version(),
                threads=THREADS, affinity=affinity, load_ns=init_wall, load_cpu_ns=init_cpu,
                warm_ns=warm_wall, warm_cpu_ns=warm_cpu, seed=27081, prefix=system,
                cached=len(pre), wall_limit_ns=WALL, cpu_limit_ns=CPU, wait_g3=wait_g3,
                seeds=SEEDS, n_ctx=512, n_gpu_layers=0)
    dump(out/'live.json', info)

    def infer(key):
        start, cpu0 = wall(), cpu()
        label = keyname(key)
        s, u, letters = catalog[label]
        p = prompt(MODEL, s, u)
        ids = enc(p)
        opt = [enc(p+x) for x in letters]
        assert ids[:len(pre)] == pre and len(pre) < len(ids) < 512
        assert all(o[:-1] == ids for o in opt)
        codes = [o[-1] for o in opt]
        assert len(set(codes)) == len(letters) == 3
        m.n_tokens = len(pre)
        t1 = wall()
        m.eval(ids[len(pre):])
        scores = m._ctx.get_logits()
        logits = [float(scores[i]) for i in codes]
        assert all(map(math.isfinite, logits)) and len(set(logits)) > 1
        rank = sorted(range(3), key=lambda j: -logits[j])
        canon = [labels(key)[j] for j in rank]
        record = dict(id=label, sha=digest(p), n=len(ids), prep_ns=t1-start,
                      ids=codes, logits=logits, rank=rank, canon=canon)
        record.update(ns=wall()-start, cpu_ns=cpu()-cpu0)
        return record

    def policy(b):
        start, cpu0 = wall(), cpu()
        calls = []
        ranks = None
        if gate != 'G3' or wait_g3:
            for org, card in zip(b['org'], observe(b), strict=True):
                if wall()-start >= WALL or cpu()-cpu0 >= CPU:
                    break
                rotation = (int(org)+seed+int(b['t'])) % 3
                calls.append(infer((*card, rotation)))
            if len(calls) == 6:
                ranks = [v['canon'] for v in calls]
        choice = np.full(6, 2, dtype=np.intp)
        detail = {}
        t1, c1 = wall(), cpu()
        if t1-start < WALL and c1-cpu0 < CPU and (ranks is not None or (gate == 'G3' and not wait_g3)):
            chosen, detail = decide(b, ranks, gate)
            # Check the proposed atomic commitment against the same firm ledger.
            use = np.zeros_like(b['free'])
            for i, a in enumerate(chosen):
                if a != 2:
                    use[:b['duration'][i, a], b['pool'][i, a]] += b['cost'][i, a]
            assert (use <= b['free']).all() and (chosen != 2).sum() <= b['max_new']
            choice[:] = chosen
        dt, dc = wall()-start, cpu()-cpu0
        late = dt >= WALL or dc >= CPU
        if late:
            choice[:] = 2
        record = dict(t=b['t'], ns=dt, cpu_ns=dc, ctrl_ns=dt-(t1-start),
                      ctrl_cpu_ns=dc-(c1-cpu0), timeout=late, calls=calls,
                      committed=choice.tolist(), solver=detail)
        batches.append(record)
        return choice, {'ranks': ranks} if ranks is not None and gate != 'G3' else {}

    try:
        with path.open('x') as stream:
            for i, seed in enumerate(SEEDS):
                gates = ('G1', 'G2', 'G3')
                for gate in gates[i:]+gates[:i]:
                    batches = []
                    result = simulate(seed, policy)
                    assert len(batches) == 12
                    data = dict(gate=gate, seed=seed, batches=batches, result=result)
                    append(stream, data)
                    print(seed, gate, 'batches', len(batches), 'calls',
                          sum(len(x['calls']) for x in batches), 'timeouts',
                          sum(x['timeout'] for x in batches), flush=True)
    finally:
        m.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--wait-g3', action='store_true')
    run(**vars(parser.parse_args()))
