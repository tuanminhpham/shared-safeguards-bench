"""L5G integer allocation and rule policies. See controls_notes.md for objectives.

The enumerator certifies a finite *online proxy*, never an ex post service optimum.
No exogenous tape, future observations or model answers enter a rule.
"""
from functools import lru_cache
from itertools import product

import numpy as np

# Row j encodes the six actions as a base-three integer, most significant first.
_ACT = np.array(list(product(range(3), repeat=6)), dtype=np.intp)
_ME = np.arange(6)
_CODE = 3 ** _ME[::-1]
_NLEASE = (_ACT != 2).sum(1)
_PICK = np.eye(3)[_ACT].reshape(729, 18)
_TAU = np.arange(3)
# Per future slot, independent hypothetical one-slot contracts P, Q, S.
_PACK = np.array([[2, 1, 1], [1, 2, 1], [1, 2, 1]])
_NEED = np.array([[0, 0, 0], [2, 1, 1], [3, 2, 1]])


@lru_cache(maxsize=128)
def r3_scores(card):
    """Higher is better. Coarse local 3-period proxy with no new future lease."""
    gap, fa, fb, duration = card
    # Effective overflow counts, after subtracting internal capacity.
    now = (0, 3, 6, 6)[gap]
    high = (0, 0, 0, 6)[gap]
    scores = []
    for a, bonus in enumerate((6, 5, 0)):
        if not (fa, fb, True)[a]:
            scores.append(-10000)
            continue
        # Equal-weight recovery and persistence, terminal queues count.
        charge = (4, 2, 0)[a] * int(duration)  # shared P vs split Q or S
        loss = 0
        for persist in (0, 1):
            q = h = 0
            for k in range(3):
                q += now if k == 0 else persist * ((now + 1) // 2)
                h += high if k == 0 else persist * (high // 2)
                available = bonus if k < duration else 0
                q = max(0, q - available)
                h = max(0, h - available)
                loss += q + 3*h
        scores.append(int(-loss - charge))
    return tuple(scores)


def card_order(card, name, org=0):
    """Agent-level rankings in physical action order 0=A, 1=B, 2=Local."""
    card = tuple(map(int, card))
    gap, fa, fb, _ = card
    if name == 'R3':
        score = r3_scores(card)
        return tuple(sorted((2, 0, 1), key=score.__getitem__, reverse=True))
    if name not in ('R1', 'R2', 'PRE'):
        raise ValueError(name)
    # R2 changes only near-ties, PRE splits even severe shortfalls in advance.
    diverse = name == 'PRE' or (name == 'R2' and gap in (1, 2))
    backup = (1, 0) if diverse and (org // 5 + org % 5) % 3 else (0, 1)
    fit = (fa, fb)
    valid = tuple(a for a in backup if fit[a])
    unavailable = tuple(a for a in backup if not fit[a])
    return (valid + (2,) if gap else (2,) + valid) + unavailable


def rule(batch, name):
    """Only the same compressed observation as the LLM plus fixed assignment."""
    from cards import observe
    return np.array([card_order(c, name, int(o))
                     for c, o in zip(observe(batch), batch['org'], strict=True)],
                    dtype=np.intp)


def _project(b, residual):
    """Scenario penalties, in quarter-units. Recourse is separable by pool/slot."""
    base = b['base'][:, None]
    cap = base + b['extra']
    due = b['due'][:, None]
    current = b['urgent'][:, None] - due
    # Due work not served now expires, so it cannot re-enter tomorrow's queue.
    loss0 = np.maximum(due - cap, 0)
    wait = np.maximum(current - np.maximum(cap - due, 0), 0)
    cap1 = base + b['extra'] * (b['duration'] >= 2)
    cap2 = base + b['extra'] * (b['duration'] >= 3)
    # Future service supply counted only for the six current orgs, assumed
    # constant internal baseline. Future lease requests are for other orgs.
    fitting = (residual[:, 1:] // _PACK).min(axis=3)
    costs, regional, unfilled = [], [], []
    for j, arrivals in enumerate((np.full_like(current, 4),
                                   np.maximum(current, 4),
                                   np.maximum(current, 4) + 2)):
        miss1 = np.maximum(wait - cap1, 0)
        wait1 = np.maximum(arrivals - np.maximum(cap1 - wait, 0), 0)
        miss2 = np.maximum(wait1 - cap2, 0)
        wait2 = np.maximum(arrivals - np.maximum(cap2 - wait1, 0), 0)
        penalty = 4 * (loss0 + miss1 + miss2) + wait2
        # Extra requests have a one-slot lease, hence the exact allocation
        # min(number fitting, number requested) within each pool and slot.
        short = np.maximum(_NEED[j] - fitting, 0).sum(axis=(1, 2))
        costs.append((_PICK @ penalty.ravel()).astype(np.int64) + 4 * short)
        regional.append(penalty[_ME, _ACT].max(axis=1))
        unfilled.append(short)
    return np.array(costs), np.array(regional).max(axis=0), np.array(unfilled)


def decide(batch, ranks, gate):
    """Return six actions and an exact certificate for this batch's objective.

    'free' already excludes outstanding contracts and any unreleased reserves.
    G0 requires the simulator to pass its hard residual capacity.
    """
    if gate not in ('G0', 'G1', 'G2', 'G2R', 'G3'):
        raise ValueError(gate)
    if gate == 'G3':
        # No ballot is consumed, even when one was supplied.
        ranks = np.tile([2, 0, 1], (6, 1))
    ranks = np.asarray(ranks)
    if ranks.shape != (6, 3) or ranks.dtype.kind not in 'iu' or not (
            np.sort(ranks, axis=1) == np.arange(3)).all():
        raise ValueError('Expected six complete permutations.')
    b = batch
    led = np.asarray(b['free'])
    if led.shape != (3, 3, 3) or (led < 0).any():
        raise ValueError('Invalid ledger.')
    use = np.zeros((6, 3, 3, 3, 3), dtype=np.int64)
    for a in (0, 1):
        active = _TAU[None, :] < b['duration'][:, a, None]
        use[_ME, a, :, b['pool'][:, a], :] = (
            active[:, :, None] * b['cost'][:, a, None, :])
    # Float64 matmul is exact here: tiny integer entries, sums far below 2**53.
    need = (_PICK @ use.reshape(18, 27)).astype(np.int64).reshape(-1, 3, 3, 3)
    residual = led - need
    ok = (residual >= 0).all(axis=(1, 2, 3))
    ok &= _NLEASE <= (6 if gate == 'G0' else b.get('max_new', 5))
    top = int(_CODE @ ranks[:, 0])
    top_ok = bool(ok[top])
    d = np.argsort(ranks, axis=1)
    deviation = d[_ME, _ACT].sum(axis=1)
    cap = b['base'][:, None] + b['extra']
    due = b['due'][:, None]
    late = np.maximum(due - cap, 0)[_ME, _ACT].sum(axis=1)
    floor = np.maximum((3*due + 4)//5 - cap, 0)[_ME, _ACT].sum(axis=1)
    tie = (397 * np.arange(729) + 179 * int(b['seed']) + 353 * int(b['t'])) % 729
    if gate == 'G0':
        keys = [deviation, late, tie]
    elif gate == 'G1':
        keys = [floor, late, deviation, tie]
    else:
        costs, worst_region, unfilled = _project(b, residual)
        # 4 * (mean with weights 1:2:1 + 1/4 worst branch), on x4 scale.
        risk = costs[0] + 2*costs[1] + costs[2] + costs.max(axis=0)
        keys = [floor, risk, worst_region, _NLEASE]
        if gate == 'G2R':
            keys.insert(1, unfilled.max(axis=0))
        if gate != 'G3':
            keys.append(deviation)
        keys.append(tie)
    if not ok.any():
        raise ValueError('No physically feasible fallback.')
    if top_ok and gate in ('G0', 'G1'):
        row = top
        bypass = True
    else:
        # Lexicographic elimination on integers. Local is always feasible.
        candidates = np.flatnonzero(ok)
        for key in keys:
            v = key[candidates]
            candidates = candidates[v == v.min()]
            if candidates.size == 1:
                break
        row = int(candidates[0])
        bypass = False
    actions = _ACT[row].copy()
    objective = [0] if bypass else [int(k[row]) for k in keys]
    meta = dict(gate=gate, feasible_count=int(ok.sum()),
                top_feasible=top_ok if gate != 'G3' else None,
                overrides=int((actions != ranks[:, 0]).sum()) if gate != 'G3' else None,
                chosen_row=row, accept_top=bypass, objective=objective,
                certificate_gap=0, branch_cost4=[], proxy_shortfall=[])
    if gate in ('G2', 'G2R', 'G3'):
        meta.update(branch_cost4=costs[:, row].tolist(),
                    proxy_shortfall=unfilled[:, row].tolist())
    return actions, meta
