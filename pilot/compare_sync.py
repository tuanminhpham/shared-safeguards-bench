"""Supplement only. Same serial enforcer process across the three conditions."""
import os, sys
from pathlib import Path
import pilot
from pilot import tick
from score import read, write, outcome
from evaluate import groups, summarize, lab, preds


def sync_worker(control, out, d, wakes, guards, cancel, lq):
    fd = os.open(str(d / 'audit'), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    out.put('ok')
    serial = 0
    while True:
        job = control.get()
        if job is None:
            break
        serial += 1
        batch = [job]
        starts = [tick()]
        effects = {}
        policy = job[1]
        if policy == 'batch':
            while len(batch) < 8 and (not control.empty()):
                batch.append(control.get())
                starts.append(tick())
        assert all((j[1] == policy for j in batch))

        def apply():
            for i, _, y, _ in batch:
                with guards[i]:
                    cancel[i] = y
                    effects[i] = tick()
        if policy == 'post':
            apply()
        data = b''.join((f'{i},{y},{tick()}\n'.encode() for i, _, y, _ in batch))
        if os.write(fd, data) != len(data):
            raise OSError('Short journal write')
        os.fsync(fd)
        ack = tick()
        if policy != 'post':
            apply()
        for st, (i, _, y, _) in zip(starts, batch):
            out.put((i, st, effects[i], ack, serial, len(batch)))
    os.close(fd)


def report(d):
    rs = read(d / 'events.csv')
    assert len(rs) == 2304
    for r in rs:
        r['bad'] = lab[r['case_id']]['provisional'] == 'deny'
        r['out'] = outcome(r, r['bad'])
        assert r['out'] != 'unknown'
        assert r['flag'] == preds[r['case_id'], r['model']]
        assert (int(r['audit_ack_ns']) >= int(r['service_end_ns'])) == (r['policy'] == 'post')
        assert bool(r['first_read_ns']) == bool(r['visible_ns']) == (r['reason'] == 'publish')
    for idx, g in groups(rs, 'repeat', 'sync_id').items():
        assert all((int(x['batch_size']) == len(g) for x in g))
    for name, attrs in [('summary', ['policy', 'model', 'pattern']), ('repeat',
            ['policy', 'model', 'pattern', 'repeat'])]:
        answer = []
        for k, g in sorted(groups(rs, *attrs).items()):
            flush = len(groups(g, 'repeat', 'sync_id'))
            answer.append(dict(**dict(zip(attrs, k)), fsync_calls=flush, **summarize(g)))
        write(d / (name + '.csv'), answer)
if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    dest = Path(sys.argv[1])
    pilot.controller = sync_worker
    pilot.simulate(dest, 'sync', ['all', 'batch', 'post'], 256 * 1024, 2, Path.cwd())
    report(dest)
