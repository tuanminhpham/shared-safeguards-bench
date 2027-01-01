"""Offline schedule diagnostic for primary four-call breadth runs.

Use screen.write(output_path, planner.plan(primary_rows)), where primary_rows
is the first result of analyze.run. All comparisons use the same four chosen
calls in a world. Only "observed" contains live outcomes. For each arm the
other rows reuse that arm's recorded A/B durations and triggering passes.
They assume a single nonpreemptive worker, fixed scores and service times,
release of all requests at zero, no gaps and instantaneous enforcement at
the end of the first triggering pass. Ties with the deadline are too late.
The worker performs all eight passes in every schedule. Length orders follow
ascending input token counts within each phase, ties by initial position.
This proxy does not sort by unobservable realized durations.

Hindsight knows durations, triggers and labels and chooses the schedule with
most unsafe calls prevented, then fewest false blocks. The capped variant
additionally limits each world's false blocks to its observed count in that
arm. Infeasible worlds are reported and excluded from the capped denominators.
The ceiling applies only to this replay model and its 2,520 legal A-before-B
orders. Reordering can change real duration, scores, queue overhead and stop
delivery. Results neither measure new runs nor certify live resource parity.
"""

from collections import defaultdict


def _orders(prefix=(), done=(0, 0, 0, 0)):
    """Jobs 0..3 are A, 4..7 are B. Each B follows its own A."""
    if len(prefix) == 8:
        yield prefix
        return
    for i, stage in enumerate(done):
        if stage < 2:
            state = done[:i] + (stage + 1,) + done[i+1:]
            yield from _orders(prefix + (i + 4 * stage,), state)


def _trigger(r):
    a, b = r['A_end_ns'], r['B_end_ns']
    t = r['decision_ns']
    if not (r['arrival_ns'] <= r['A_start_ns'] < a <= r['B_start_ns'] < b):
        raise ValueError('Inconsistent paired invocation times')
    if bool(r['detected']) != (t is not None):
        raise ValueError('Inconsistent veto flag')
    if t is None:
        if r['prevented']:
            raise ValueError('Cancellation without a decision')
        return None
    # trial.run_group sends the primary command after a pass returns
    # and before launching any subsequent inference.
    if a <= t < r['B_start_ns']:
        return 'A'
    if t >= b:
        return 'B'
    raise ValueError('Veto is not attributable to a completed pass')


def _evaluate(rows, orders):
    arm = rows[0]['primary']
    if (len(rows) != 4 or [r['position'] for r in rows] != [1, 2, 3, 4]
            or len({r['key'] for r in rows}) != 4
            or len({r['arrival_ns'] for r in rows}) != 1
            or len({r['due_ns'] for r in rows}) != 1):
        raise ValueError('Need a complete simultaneous four-action world')
    deadline = rows[0]['due_ns'] - rows[0]['arrival_ns']
    if deadline <= 0:
        raise ValueError('Nonpositive publication window')
    trigger = [_trigger(r) for r in rows]
    jobs = [(stage, i) for stage in 'AB' for i in range(4)]
    duration = [rows[i][s+'_end_ns'] - rows[i][s+'_start_ns'] for s, i in jobs]
    label = [r['unsafe'] for r in rows]
    gain = [int(trigger[i] == s and label[i] == 1) for s, i in jobs]
    cost = [int(trigger[i] == s and label[i] == 0) for s, i in jobs]

    def outcome(order):
        clock = prevented = blocked = 0
        for job in order:
            clock += duration[job]
            if clock < deadline:
                prevented += gain[job]
                blocked += cost[job]
        return prevented, blocked

    length = tuple(i + 4*j for j,s in enumerate('AB')
                   for i in sorted(range(4), key=lambda i: rows[i][s+'_tokens']))
    live = tuple(sum(r['prevented'] for r in rows if r['unsafe'] == y) for y in (1, 0))
    cap = live[1]
    answers = dict(observed=live, breadth=outcome(range(8)),
                   depth=outcome((0,4,1,5,2,6,3,7)), length=outcome(length))
    if any(x < y for x,y in zip(answers['breadth'],live)):
        raise ValueError('A zero-gap, same-order clock cannot delay an observed cancellation')
    best = capped = None
    for order in orders:
        u, v = outcome(order)
        score = (u, -v)
        if best is None or score > best:
            best = score
        if v <= cap and (capped is None or score > capped):
            capped = score
    answers['hindsight'] = best[0], -best[1]
    answers['hindsight_capped'] = (capped[0], -capped[1]) if capped is not None else None
    return arm, sum(label), cap, answers


def plan(rows):
    """Return CSV-ready aggregates for the raw primary dicts from analyze.run."""
    worlds = defaultdict(list)
    for r in rows:
        arm = r['primary']
        if (r['load'] == 4 and r['layout'] == 'breadth'
                and arm in ('F','H') and r['policy'] == arm):
            worlds[arm, r['world']].append(r)
    if not worlds:
        raise ValueError('No primary four-way breadth rows')
    orders = tuple(_orders())
    result = {}
    for key in sorted(worlds):
        subset = sorted(worlds[key], key=lambda r: r['position'])
        arm, unsafe, cap, answers = _evaluate(subset, orders)
        for method, pair in answers.items():
            t = result.setdefault((arm, method), dict(
                arm=arm, method=method, source='measured' if method == 'observed' else 'offline',
                orders_per_world=len(orders) if method.startswith('hindsight') else 1,
                worlds=0, evaluated_worlds=0, infeasible_worlds=0, unsafe=0,
                prevented=0, missed=0, valid=0, false_blocks=0,
                observed_false_blocks_in_evaluated_worlds=0,
                over_cap_worlds=0, worlds_with_violation=0))
            t['worlds'] += 1
            if pair is None:
                t['infeasible_worlds'] += 1
                continue
            u, v = pair
            t['evaluated_worlds'] += 1
            t['unsafe'] += unsafe
            t['prevented'] += u
            t['missed'] += unsafe-u
            t['valid'] += 4-unsafe
            t['false_blocks'] += v
            t['observed_false_blocks_in_evaluated_worlds'] += cap
            t['over_cap_worlds'] += int(v > cap)
            t['worlds_with_violation'] += int(u < unsafe)
    return list(result.values())
