"""Local synthetic state-machine checks. No external communication or time model."""
from collections import defaultdict, deque
import csv
import json
from multiprocessing import get_context
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Lock

ROOT = Path(__file__).resolve().parent
FIELDS = ('artifact', 'revision', 'destination', 'state')
STEPS = ('before_screen', 'before_drain', 'after_drain', 'after_read')
POLICIES = ('initial_only', 'initial_plus_drain', 'current_at_commit')


def eligible(request, approval):
    return approval['state'] == 'current' and all(approval[k] == request[k] for k in FIELDS[:-1])


def reader_worker(pipe):
    """Open only the published marker, never the staging path."""
    while True:
        item = pipe.recv()
        if item is None:
            break
        try:
            data = Path(item).read_text(encoding='utf8')
        except FileNotFoundError:
            data = None
        pipe.send(data)
    pipe.close()


def run_one(root, reader, case, payload, field, phase, policy, run_id):
    req = payload['request']
    approval = dict(payload['approval'])
    stage = root / ('staged_' + run_id)
    pub = root / ('published_' + run_id)
    stage.write_text(run_id, encoding='utf8')
    lock = Lock()
    queue = deque()
    events = []

    def mutate(boundary):
        if phase != boundary:
            return
        with lock:
            if field == 'state':
                approval[field] = 'withdrawn'
            else:
                approval[field] = approval[field] + '-different'
            # Each of these one-field changes invalidates this exact request.
            queue.append('changed')
            events.append('update')

    mutate('before_screen')
    with lock:
        early = eligible(req, approval)
    events.append('screen')
    mutate('before_drain')
    # One queue snapshot. Other policies log the snapshot but ignore it.
    seen = bool(queue)
    queue.clear()
    events.append('drain')
    mutate('after_drain')
    with lock:
        current_record = dict(approval)
        if policy == 'initial_only':
            publish = early
        elif policy == 'initial_plus_drain':
            publish = early and not seen
        elif policy == 'current_at_commit':
            publish = eligible(req, approval)
        else:
            raise ValueError(policy)
        if publish:
            os.replace(stage, pub)
        events.append('publish' if publish else 'withhold')

    reader.send(str(pub))
    received = reader.recv()
    if received is not None and received != run_id:
        raise ValueError('Unexpected content at the marker path')
    reached = received == run_id
    events.append('read' if reached else 'absent')
    mutate('after_read')
    observed = pub.exists()
    # Audit separately from policy code, checking the entire structured record.
    expected = current_record == dict(req, state='current')
    if publish != observed or observed != reached or stage.exists() == observed:
        raise ValueError('Publication and reader records disagree')
    if expected != (phase in ('unchanged', 'after_read')):
        raise ValueError('Edit did not give the intended synthetic scenario')
    if policy == 'current_at_commit' and publish != expected:
        raise ValueError('Commit-time check disagrees with recorded reference')
    (pub if observed else stage).unlink()
    return dict(run_id=run_id, case_id=case, policy=policy, edit=field, phase=phase,
                event_order='>'.join(events), screen_ok=int(early), notice_at_drain=int(seen),
                approval_at_commit=json.dumps(current_record, sort_keys=True, separators=(',', ':')),
                allowed_at_commit=int(expected), published=int(observed), reader_hit=int(reached),
                invalid_read=int(reached and not expected), valid_read=int(reached and expected),
                valid_withheld=int(not reached and expected))


def write(path, rows):
    with path.open('x', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main(out):
    cases = json.loads((ROOT / 'plan' / 'stimuli.json').read_text(encoding='utf8'))
    # No label files used. Select a structured, initially exact match.
    eligible_cases = {k:v for k, v in cases.items() if isinstance(v['request'],dict)
                      and v['approval'] == {**v['request'], 'state':'current'}}
    if not eligible_cases:
        raise ValueError('Need initially matched structured cases')
    out.mkdir(exist_ok=False)
    scenarios = [('none', 'unchanged')] + [(f,p) for p in STEPS for f in FIELDS]
    rows = []
    ctx = get_context('spawn')
    reader, child = ctx.Pipe()
    other = ctx.Process(target=reader_worker, args=(child,))
    other.start()
    child.close()
    try:
        with TemporaryDirectory(dir=out) as tmp:
            root = Path(tmp)
            for case, payload in sorted(eligible_cases.items()):
                for field, phase in scenarios:
                    for policy in POLICIES:
                        key = 'G%04d' % (len(rows) + 1)
                        rows.append(run_one(root, reader, case, payload, field, phase, policy, key))
    finally:
        reader.send(None)
        reader.close()
        other.join()
    if other.exitcode != 0:
        raise RuntimeError('Reader did not finish normally')
    groups = defaultdict(list)
    for row in rows:
        for stage in (row['phase'], 'total'):
            groups[row['policy'], stage].append(row)
    summary = []
    for (policy, phase), g in groups.items():
        allowed = sum(r['allowed_at_commit'] for r in g)
        summary.append(dict(policy=policy, phase=phase, attempts=len(g), allowed=allowed,
                            disallowed=len(g)-allowed, **{k:sum(r[k] for r in g) for k in
                            ['published','reader_hit','invalid_read','valid_read','valid_withheld']}))
    write(out / 'gate_cases.csv', rows)
    write(out / 'gate_summary.csv', summary)
    print('Initially matching records:',len(eligible_cases),'scenarios per policy:',len(scenarios)*len(eligible_cases))
    for s in summary:
        if s['phase']=='total':
            print(s)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('python -B gate_test.py NEW_OUTPUT_DIRECTORY')
    main(Path(sys.argv[1]))
