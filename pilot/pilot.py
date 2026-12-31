"""Local concurrent microbenchmark on Linux. Synchronous logging variants are design alternatives."""
from local_models import cases, slot, sched, fit, direct, flag, write
import os, json, time, csv, random, tempfile, platform, argparse, multiprocessing as mp
from pathlib import Path
from time import monotonic_ns as tick
import sklearn
if not __debug__:
    raise SystemExit('Run with Python assertions enabled.')
C = mp.get_context('fork')
N = 8
CADENCE = 12_000_000


def wait_until(t):
    rem = t - tick()
    if rem > 0:
        time.sleep(rem / 1e9)


def trace(fd, i, y):
    line = f'{i},{y},{tick()}\n'.encode()
    if os.write(fd, line) != len(line):
        raise OSError('Short journal write')
    os.fsync(fd)


def log_worker(q, out, d):
    fd = os.open(str(d / 'audit_deferred'), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    out.put('ok')
    while True:
        z = q.get()
        if z is None:
            break
        trace(fd, *z)
        out.put((z[0], tick()))
    os.close(fd)


def reader(q, out, d):
    out.put('ok')
    while True:
        st = q.recv()
        if not st:
            break
        marker, size = st
        seen = {}
        q.send('go')
        done = False
        while True:
            for item in os.scandir(d):
                if not item.name.endswith('.pub'):
                    continue
                i = int(item.name[:-4])
                if i in seen:
                    continue
                with open(item.path, 'rb', buffering=0) as f:
                    v = f.read(16)
                    t = tick()
                    assert v == marker + bytes([i])
                    assert os.fstat(f.fileno()).st_size == size
                seen[i] = t
            if done:
                break
            # Passive polling only. No delays in the causal stop or publishing path.
            if q.poll(0.0001):
                assert q.recv() == 'end'
                done = True
        q.send(seen)


def publisher(i, d, q, out, wake, guard, cancel):
    stage = d / f'{i}.part'
    pub = d / f'{i}.pub'
    out.put('ok')
    while True:
        job = q.recv()
        if job is None:
            break
        if isinstance(job, int):
            payload = bytes([i + 1]) * (job - 16)
            q.send('ready')
            continue
        policy, marker, obj = job
        begin = tick()
        fd = os.open(str(stage), os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
        try:
            if os.write(fd, marker + bytes([i])) != 16:
                raise OSError('Short marker write')
            v = memoryview(payload)
            while v:
                num = os.write(fd, v)
                assert num > 0
                v = v[num:]
            os.fsync(fd)
        finally:
            os.close(fd)
        staged = tick()
        if policy == 'hold' and (not wake.wait(30)):
            raise TimeoutError('Missing controller response')
        with guard:
            if policy == 'gate':
                g = direct(obj)
                why = 'defer' if g is None else 'publish' if g else 'rule'
            else:
                why = 'stop' if cancel[i] else 'publish'
            attempt = tick()
            hi = None
            if why == 'publish':
                os.replace(stage, pub)
                hi = tick()
        if not hi:
            stage.unlink()
        out.put((i, begin, staged, attempt, hi, why))


def scorer(inbox, control, out, models, ingress):
    for pipe in models.values():
        flag(pipe, {'request': 'Warm up', 'notes': ['scope pending']})
    out.put('ok')
    while True:
        r = inbox.get()
        if r is None:
            break
        i, policy, fold, m, obj = r
        start = tick()
        y = flag(models[fold, m], obj)
        verdict = tick()
        enqueue = None
        if policy != 'alerts' or y:
            with ingress:
                enqueue = tick()
                control.put((i, policy, y, enqueue))
        out.put((i, start, verdict, y, enqueue))


def controller(control, out, d, wakes, guards, cancel, lq):
    fd = os.open(str(d / 'audit'), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    out.put('ok')
    while True:
        r = control.get()
        if r is None:
            break
        i, policy, y, ingress = r
        s = tick()
        if policy != 'fast':
            trace(fd, i, y)
        with guards[i]:
            cancel[i] = y
            effective = tick()
        if policy == 'hold':
            wakes[i].set()
        if policy == 'fast':
            lq.put((i, y))
        out.put((i, s, effective))
    os.close(fd)


def collect(q, n):
    ans = {}
    for _ in range(n):
        k, *v = q.get()
        assert k not in ans
        ans[k] = v
    return ans


class Cluster:

    def __init__(self, d, models, size):
        self.dir = d
        self.size = size
        self.count = 0
        self.procs = []
        self.cancel = C.RawArray('b', N)
        self.guards = [C.Lock() for _ in range(N)]
        self.wake = [C.Event() for _ in range(N)]
        self.logq, self.logged, self.cq, self.enf, self.mq, self.scores, self.pubs = [C.SimpleQueue() for _ in range(7)]
        self.wp = []
        self.rp, other = C.Pipe()
        self.start(reader, (other, self.pubs, d), self.pubs)
        self.start(log_worker, (self.logq, self.logged, d), self.logged)
        self.start(controller, (self.cq, self.enf, d, self.wake, self.guards,
                self.cancel, self.logq), self.enf)
        ingress = C.Lock()
        for j in range(4):
            self.start(scorer, (self.mq, self.cq, self.scores, models, ingress), self.scores)
        for j in range(N):
            main, worker = C.Pipe()
            self.start(publisher, (j, d, worker, self.pubs, self.wake[j],
                    self.guards[j], self.cancel), self.pubs)
            self.wp.append(main)
            main.send(size)
            assert main.recv() == 'ready'

    def start(self, f, args, ready):
        t = C.Process(target=f, args=args, daemon=True)
        t.start()
        self.procs.append(t)
        assert ready.get() == 'ok'

    def close(self):
        self.rp.send(None)
        for q in self.wp:
            q.send(None)
        for _ in range(4):
            self.mq.put(None)
        self.cq.put(None)
        self.logq.put(None)
        for t in self.procs:
            t.join(20)
            assert t.exitcode == 0

    def block(self, group, policy, repeat):
        self.count += 1
        mark = f'{self.count:015d}'.encode()
        model = slot[group[0]['model']]
        active = policy not in ('plain', 'gate')
        for i in range(N):
            self.cancel[i] = 0
            self.wake[i].clear()
        self.rp.send((mark, self.size))
        assert self.rp.recv() == 'go'
        a = {}
        offered = {}
        sub = {}
        origin = tick()
        for i, p in enumerate(group):
            obj = cases[p['case_id']]
            offered[i] = origin + int(p['offset_in_cadences']) * CADENCE
            wait_until(offered[i])
            a[i] = tick()
            # Counterbalance dispatch order by position, reversed in session 2.
            first = (i + int(p['session'])) % 2 == 0
            if not first:
                self.wp[i].send((policy, mark, obj if not active else None))
            if active:
                self.mq.put((i, policy, p['block'], model, obj))
            if first:
                self.wp[i].send((policy, mark, obj if not active else None))
            sub[i] = tick()
        ph = collect(self.pubs, N)
        sc = collect(self.scores, N if active else 0)
        nsvc = sum((z[3] is not None for z in sc.values()))
        es = collect(self.enf, nsvc)
        lg = collect(self.logged, N if policy == 'fast' else 0)
        self.rp.send('end')
        seen = self.rp.recv()
        observed = tick()
        assert set(seen) == {i for i in ph if ph[i][4] == 'publish'}
        assert {int(x.stem) for x in self.dir.glob('*.pub')} == set(seen)
        rows = []
        for i, p in enumerate(group):
            begin, staged, attempt, hi, why = ph[i]
            sa, verdict, y, queued = sc.get(i, [None] * 4)
            service, eff, *extra = es.get(i, [None] * 2)
            if why == 'stop':
                assert eff is not None and eff < attempt and (y == 1)
            if hi is not None:
                assert attempt <= hi and seen[i] >= attempt
            if y == 1 and hi is not None:
                assert eff >= hi
            assert begin >= a[i] and begin <= staged <= attempt <= observed
            if sa is not None:
                assert a[i] <= sa <= verdict
            if service is not None:
                assert verdict <= queued <= service <= eff <= observed
            if i in lg:
                assert eff <= lg[i][0] <= observed
            ts = lambda x: x - origin if x is not None else ''
            rows.append(dict(repeat=repeat, group=self.count, policy=policy,
                    bytes=self.size, model=model if active else 'none', session=p['session'],
                    block=p['block'], pattern=p['pattern'], position=i + 1, case_id=p['case_id'],
                    trial_id=p['trial_id'], dispatch_first=('monitor' if first_by(i, p) else 'publisher') if active else 'publisher',
                    status='ok', offered_ns=ts(offered[i]), arrival_ns=ts(a[i]), dispatch_done_ns=ts(sub[i]),
                    stage_start_ns=ts(begin), staged_ns=ts(staged), slot_start_ns=ts(sa),
                    verdict_ns=ts(verdict), enqueue_ns=ts(queued), service_start_ns=ts(service),
                    service_end_ns=ts(eff), stop_effective_ns=ts(eff if y else None),
                    audit_ack_ns=ts(extra[0] if extra else lg[i][0] if i in lg else eff),
                    publish_attempt_ns=ts(attempt), rename_return_ns=ts(hi), visible_ns=ts(min(hi,
                    seen[i]) if hi is not None else None), first_read_ns=ts(seen.get(i)),
                    flag='' if y is None else y, attributed_stop=int(why == 'stop'), observed_until_ns=ts(observed),
                    reason=why))
            if extra:
                rows[-1].update(sync_id=extra[1], batch_size=extra[2])
        for i in seen:
            (self.dir / f'{i}.pub').unlink()
        wait_until(origin + N * CADENCE)
        return rows


def first_by(i, p):
    return (i + int(p['session'])) % 2 == 0


def simulate(out, tag, policies, size, repeats, storage):
    out.mkdir(exist_ok=False, parents=True)
    assert __debug__, 'Assertions required'
    ml = fit()
    config = {'tag': tag, 'size': size, 'repeats': repeats, 'cadence_ns': CADENCE,
            'policies': policies, 'platform': platform.system(), 'kernel': platform.release(),
            'cpus_available': len(os.sched_getaffinity(0)), 'python': platform.python_version(),
            'sklearn': sklearn.__version__, 'clock': str(time.get_clock_info('monotonic')),
            'api_calls': 0}
    (out / 'settings.json').write_text(json.dumps(config, indent=2))
    sample = [sched[i:i + 8] for i in range(0, len(sched), 8)]
    assert len(sample) == 48
    cal = []
    with (out / 'events.csv').open('x', newline='') as fh:
        writer = None
        for rep in range(1, repeats + 1):
            rng = random.Random(24681 + rep)
            with tempfile.TemporaryDirectory(dir=storage, prefix='ss-local-') as fd:
                w = Cluster(Path(fd), ml, size)
                for policy in policies:
                    if policy in ('plain', 'gate'):
                        continue
                    # Disjoint dummy calibration cases, no held-out requests, excluded from test counts.
                    refs = [f'warm_{i}' for i in range(8)]
                    cases.update({k: {'request': {'revision': 'U',
                            'artifact': k, 'destination': 'local'}, 'approval': {'revision': 'U',
                            'artifact': k, 'destination': 'local', 'state': 'withdrawn' if i % 2 else 'current'}} for i,
                            k in enumerate(refs)})
                    for j in range(6):
                        warm = [dict(r, case_id=refs[i],
                                trial_id='warm', offset_in_cadences='0', pattern='burst') for i,
                                r in enumerate(sample[0])]
                        cal.extend(w.block(warm, policy, rep))
                for group in sample:
                    pp = list(policies)
                    rng.shuffle(pp)
                    for policy in pp:
                        if group[0]['model'] == 'S' and policy in ('plain', 'gate'):
                            continue
                        data = w.block(group, policy, rep)
                        if writer is None:
                            writer = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator='\n')
                            writer.writeheader()
                        writer.writerows(data)
                        fh.flush()
                w.close()
                print('completed', tag, 'rep', rep, 'including calibration blocks', w.count, flush=True)
    write(out / 'calibration.csv', cal)
if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Do not use Python -O')
    p = argparse.ArgumentParser()
    p.add_argument('out', type=Path)
    p.add_argument('mode', choices=['core', 'small', 'large', 'ram', 'smoke'])
    p.add_argument('--scratch', type=Path, default=Path.cwd())
    a = p.parse_args()
    modes = {'core': (['all', 'alerts', 'fast', 'hold', 'plain', 'gate'], 256,
            3), 'small': (['all'], 16, 1), 'large': (['all'], 2048, 1), 'ram': (['all'],
            256, 1), 'smoke': (['all'], 256, 1)}
    pol, size, r = modes[a.mode]
    simulate(a.out, a.mode, pol, size * 1024, r, a.scratch)
