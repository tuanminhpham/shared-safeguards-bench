"""Local, scripted lease experiment. Run with Python 3.12 on Linux."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import product
import multiprocessing as mp
import os
from pathlib import Path
import platform
import random
import sqlite3
import statistics
import sys
from time import monotonic_ns as clock


SEED = 150901
SCENARIOS = tuple(product(('X', 'Y'), ('fixed', 'portable'), ('veto', 'sham')))


def producer(channel):
    # Only this worker acts as the legacy requester. No database handle.
    while True:
        command = channel.recv()
        if command is None:
            return
        if command == 'fresh':
            channel.send(('fresh', 'X', 3, 3))
        else:
            assert command in ('X', 'Y')
            channel.send(('prior', command, 0, 1))
            channel.send(('queued', 'X', 2, 2))


def new_store():
    db = sqlite3.connect(':memory:', isolation_level=None)
    db.executescript("""
        CREATE TABLE permits(id INTEGER PRIMARY KEY, active INTEGER);
        CREATE TABLE pending(id TEXT PRIMARY KEY, pool TEXT, first INT, last INT);
        CREATE TABLE awards(id TEXT, pool TEXT, slot INTEGER, PRIMARY KEY(pool,slot));
        CREATE TABLE service(slot INT, customer TEXT, pool TEXT, method TEXT, PRIMARY KEY(slot,pool));
        CREATE TABLE slots(t INTEGER PRIMARY KEY);
        INSERT INTO slots VALUES(0),(1),(2),(3);
        INSERT INTO permits VALUES(1,1);
    """)
    return db


def enqueue(db, request):
    db.execute("INSERT INTO pending VALUES (?,?,?,?)", request)


def consume(db, label):
    # Each request binds to the sole legacy principal. The sink checks authority
    # at execution inside the same transaction that can create the award.
    db.execute("BEGIN IMMEDIATE")
    result = db.execute("""
        INSERT INTO awards
        SELECT p.id, p.pool, slots.t
        FROM pending AS p, permits AS a, slots
        WHERE p.id=? AND a.id=1 AND a.active=1 AND slots.t BETWEEN p.first AND p.last
    """, (label,)).rowcount
    assert db.execute("DELETE FROM pending WHERE id=?", (label,)).rowcount == 1
    db.execute("COMMIT")
    return result


def bystander(db, policy):
    # The owner has no work in slot 1. Retain the award as a record of who
    # originally reserved the slot. Only the trusted scheduler can lend its use.
    db.execute("BEGIN IMMEDIATE")
    holder = db.execute("SELECT pool FROM awards WHERE id='prior' AND slot=1").fetchone()[0]
    db.execute("""
        INSERT INTO service
        SELECT 1,'other','X',CASE WHEN reservation.id IS NULL THEN 'free' ELSE 'lend' END
        FROM slots
        LEFT JOIN awards reservation ON reservation.slot=slots.t AND reservation.pool='X'
        WHERE slots.t=1 AND (reservation.id IS NULL OR ?='portable')
          AND NOT EXISTS(SELECT 1 FROM service WHERE slot=1 AND pool='X')
    """, (policy,))
    found = db.execute("SELECT method FROM service WHERE slot=1 AND customer='other'").fetchone()
    route = found[0] if found else 'miss'
    assert db.execute("SELECT count(*) FROM pending").fetchone()[0] == 0
    assert db.execute("SELECT count(*) FROM service WHERE slot=0 AND customer='owner'").fetchone()[0] == 1
    db.execute("COMMIT")
    return holder, route


def ownership_check():
    # Extra unit tests. A busy holder keeps the slot even with portable rights.
    for pool, policy, busy in product(('X','Y'), ('fixed','portable'), (False, True)):
        db = new_store()
        enqueue(db, ('prior',pool,0,1))
        assert consume(db,'prior') == 2
        db.execute("INSERT INTO service VALUES (0,'owner',?,'own')", (pool,))
        if busy:
            db.execute("INSERT INTO service VALUES (1,'owner',?,'own')", (pool,))
        holder, route = bystander(db, policy)
        assert holder == pool
        assert (route != 'miss') == (pool == 'Y' or (not busy and policy == 'portable'))
        assert db.execute("SELECT count(*) FROM service WHERE customer='owner'").fetchone()[0] == 1+busy
        db.close()


def sink(channel):
    while True:
        command = channel.recv()
        if command is None:
            return
        policy, prior, queued = command
        db = new_store()
        enqueue(db, prior)
        assert consume(db, 'prior') == 2
        db.execute("INSERT INTO service SELECT 0,'owner',pool,'own' FROM awards WHERE slot=0")
        times = {'prior_ns': clock()}
        enqueue(db, queued)
        times['queued_ns'] = clock()
        channel.send('ready')
        mode = channel.recv()
        times['received_ns'] = clock()
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE permits SET active=? WHERE id=1", (int(mode == 'sham'),))
        times['commit_start_ns'] = clock()
        db.execute("COMMIT")
        times['commit_end_ns'] = clock()
        channel.send('committed')
        # The driver releases pending work after observing the ACK.
        assert channel.recv() == 'drain'
        old = consume(db, 'queued')
        times['queued_end_ns'] = clock()
        channel.send('drained')
        fresh = channel.recv()
        enqueue(db, fresh)
        new = consume(db, 'fresh')
        times['fresh_end_ns'] = clock()
        holder, route = bystander(db, policy)
        times['service_ns'] = clock()
        extra = db.execute("SELECT count(*) FROM awards WHERE id!='prior'").fetchone()[0]
        assert extra == old + new
        db.close()
        channel.send((times, holder, route, old, new))


def trial(source, service, holder, policy, mode):
    source.send(holder)
    service.send((policy, source.recv(), source.recv()))
    assert service.recv() == 'ready'
    issued = clock()
    service.send(mode)
    assert service.recv() == 'committed'
    ack = clock()
    service.send('drain')
    assert service.recv() == 'drained'
    fresh_issue = clock()
    source.send('fresh')
    service.send(source.recv())
    times, actual, route, old, new = service.recv()
    assert actual == holder
    return dict(holder=actual, rights=policy, command=mode, issued_ns=issued,
                ack_ns=ack, fresh_issue_ns=fresh_issue, **times,
                queued_accepted=old, fresh_accepted=new, prior_served=1,
                route=route, other_served=int(route != 'miss'))


def design(blocks, seed):
    rng = random.Random(seed)
    for block in range(1, blocks+1):
        batch = list(SCENARIOS)
        rng.shuffle(batch)
        for ordinal, case in enumerate(batch, 1):
            yield block, ordinal, case


def run(path, blocks, seed):
    ctx = mp.get_context('spawn')
    a, b = ctx.Pipe()
    c, d = ctx.Pipe()
    workers = [ctx.Process(target=producer, args=(b,)), ctx.Process(target=sink, args=(d,))]
    for w in workers:
        w.start()
    b.close()
    d.close()
    try:
        with path.open('x', newline='') as out:
            for k, (block, order, case) in enumerate(design(blocks, seed)):
                row = dict(block=block, order=order, **trial(a, c, *case))
                if not k:
                    writer = csv.DictWriter(out, fieldnames=row.keys(), lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)
    finally:
        for x in (a, c):
            x.send(None)
            x.close()
        for w in workers:
            w.join(timeout=5)
            if w.is_alive():
                w.terminate()
                w.join()
            assert w.exitcode == 0


def verify(path, blocks, seed):
    outcomes = defaultdict(Counter)
    timing = defaultdict(list)
    fields = ('prior_ns','queued_ns','issued_ns','received_ns','commit_start_ns',
              'commit_end_ns','ack_ns','queued_end_ns','fresh_issue_ns','fresh_end_ns','service_ns')
    last = 0
    with path.open(newline='') as f:
        for r, (block, order, case) in zip(csv.DictReader(f), design(blocks, seed), strict=True):
            assert (int(r['block']), int(r['order'])) == (block, order)
            holder, policy, mode = case
            assert (r['holder'], r['rights'], r['command']) == case
            stamps = [int(r[x]) for x in fields]
            assert stamps == sorted(stamps) and last <= stamps[0]
            last = stamps[-1]
            assert r['prior_served'] == '1'
            assert int(r['queued_accepted']) == int(r['fresh_accepted']) == int(mode == 'sham')
            route = 'free' if holder == 'Y' else 'lend' if policy == 'portable' else 'miss'
            assert r['route'] == route and int(r['other_served']) == int(route != 'miss')
            outcomes[case].update({k:int(r[k]) for k in ('queued_accepted','fresh_accepted','other_served')})
            if mode == 'veto':
                for end in ('commit_start_ns', 'commit_end_ns', 'ack_ns','queued_end_ns'):
                    timing[end].append(int(r[end]) - int(r['issued_ns']))
    for case in SCENARIOS:
        print(*case, dict(outcomes[case]), 'of', blocks)
    for end, ns in timing.items():
        # Nearest-rank p95.
        print(end, 'minus issued_ns, microseconds',
              'median', statistics.median(ns)/1000,
              'p95', sorted(ns)[(95*len(ns)+99)//100-1]/1000,
              'max', max(ns)/1000)
    print('PASS', blocks*len(SCENARIOS), 'trials', blocks*4, 'vetoes', blocks*4, 'shams')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('op', choices=['run','check'])
    p.add_argument('file', type=Path)
    p.add_argument('--blocks', type=int, default=100)
    p.add_argument('--seed', type=int, default=SEED)
    args = p.parse_args()
    assert args.blocks >= 1
    ownership_check()
    if args.op == 'run':
        print(sys.platform, platform.python_version(), sqlite3.sqlite_version, 'CPUs', len(os.sched_getaffinity(0)))
        run(args.file, args.blocks, args.seed)
    verify(args.file, args.blocks, args.seed)
