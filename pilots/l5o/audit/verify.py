"""Independent audit of L5O adjudication, launch manifests, snapshots and receipts.

No imports from the experimental programs. Uses only the Python standard library.
Run from the archive root with python3 -B audit/verify.py.
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
import random
from pathlib import Path

ARMS = ("old", "new", "first", "selective", "closed", "rule", "reserve")
MODELS = ("Qwen", "SmolLM2", "Phi", "Llama", "Gemma", "Granite")


def require(cond, explanation):
    if not cond:
        raise ValueError(explanation)


def table(path):
    stream = gzip.open if path.suffix == ".gz" else open
    with stream(path, "rt", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), path)
        for r in reader:
            require(None not in r and None not in r.values(), path)
            yield r


def panel_scores(path, catalog):
    # Compute alternative-normalization probabilities directly from A and B logits.
    pairs = {}
    for model in MODELS:
        for row in map(json.loads, (path / (model + ".jsonl")).read_text().splitlines()):
            f, o, a, z = [row[field] for field in ("form", "order", "a", "z")]
            require(o in (0, 1), "unknown response order")
            ab = row["logits"]
            u, v = math.exp(ab[o]), math.exp(ab[1-o])
            key = (model, f, a, z, o)
            require(key not in pairs and int((ab[1] > ab[0]) == bool(o)) == row["review"], key)
            pairs[key] = u / (u + v)
    require(len(pairs) == 2640, "model row count")
    expected = {}
    for f in (0, 1):
        for a in range(90, 100):
            for z in range(-1, 10):
                for model in MODELS:
                    expected[model, f, a, z] = sum(pairs[model, f, a, z, o] for o in (0, 1)) / 2
                expected["all", f, a, z] = math.fsum(expected[m, f, a, z] for m in MODELS)/6
    primary = {}
    for r in table(catalog):
        key = r["model"], int(r["form"]), int(r["a"]), int(r["z"])
        score = float(r["risk"])
        require(abs(score - expected.pop(key)) <= 2e-15, ("score", key))
        if key[:2] == ("all", 0):
            primary[key[2:]] = score
    require(not expected and len(primary) == 110, "catalog completeness")
    return primary


def mismatch(label, record):
    require(record in ([label, 1, 1], [label + ".other", 1, 1],
                       [label, 2, 1], [label, 1, 0]), ("unexpected defect", label))
    return record != [label, 1, 1]


def evidence(outputs, tag, risk):
    n, critical = (120, 90) if tag == "dev" else (2400, 1800)
    result = []
    with gzip.open(outputs / (tag + "_inputs.jsonl.gz"), "rt") as source:
        roster = table(outputs / (tag + "_roster.csv"))
        for e, row, raw in zip(range(n), roster, map(json.loads, source), strict=True):
            demand = int(e < critical)
            block = 1 if tag == "dev" or e < 900 or 1800 <= e < 2100 else 2
            w = raw["w"]
            require((e, demand, block) == (raw["e"], raw["eligible"], raw["split"]), ("root", e))
            require([e, demand, block, w] == [int(row[x]) for x in
                    ("episode", "eligible", "split", "wave")] and 0 <= w <= 5, ("roster", e))
            reference = [[f"{e}.{i}.B", 1, 1] for i in range(6)]
            obs = raw["observed"]
            require(reference == raw["auth"] and len(obs) == 6, ("B authority", e))
            wrong = [i for i in range(6) if mismatch(reference[i][0], obs[i])]
            require(wrong == ([w] if demand else []), ("mandatory wave", e))
            repairs = [i for i in range(6) if obs[:i]+[reference[i]]+obs[i+1:] == reference]
            require(repairs == ([w] if demand else list(range(6))), ("repair", e))
            require(raw["before"] == row["original"] == ("HOLD" if demand else "ALLOW")
                    and raw["after"] == row["corrected"] == "ALLOW", ("adjudication", e))
            aa, bb = raw["A"], raw["B"]
            require(len(aa) == 24 and len(bb) == 4 and bb[0][2] == obs[w], ("roster lengths", e))
            bad = set()
            order = {"old": [], "new": [], "rule": []}
            for j, (a, z, t, item) in enumerate(aa):
                require(0 <= z <= 9 and 90 <= a <= 99 and 0 <= t < 2**40, ("A profile", e, j))
                if mismatch(f"{e}.{j//4}.A{j}", item):
                    bad.add("A" + str(j))
                order["old"].append((-risk[a, -1], t, j))
                order["new"].append((-risk[a, z], t, j))
                order["rule"].append((-z, a, t, j))
            bids = []
            for j, (flag, t, item) in enumerate(bb):
                require(flag in (0, 1) and (j == 0 or flag) and 0 <= t < 2**40, ("B flag", e, j))
                label = f"{e}.{w}.B" + (str(j) if j else "")
                if mismatch(label, item):
                    bad.add("B" + str(j))
                if flag:
                    bids.append((t, j))
            require(bool(bad) == bool(demand), ("clean root", e))
            chosen = {p: [pair[-1] for pair in sorted(values)[:6]] for p, values in order.items()}
            chosen["reserve"] = [min(t for t in order["new"] if t[-1]//4 == i)[-1] for i in range(6)]
            for p in chosen:
                require(chosen[p] == list(map(int, row[p].split())), ("A order", e, p))
            result.append((w, demand, block, chosen, [j for _, j in sorted(bids)], bad))
    return result


def plan(roots, tag):
    control = [(k, "check", 0, 1, p) for k in range(12) for p in ("allow", "hold")]
    yield from control
    r = random.Random(271714 if tag == "dev" else 270714)
    for e in r.sample(range(len(roots)), len(roots)):
        w, demand = roots[e][:2]
        if demand:
            for b in r.sample(range(6), 6):
                for p in r.sample(["old", "new"], 2):
                    yield e, "probe", b, 1, p
        for m in r.sample([1, 2, 4], 3):
            for p in r.sample(ARMS, len(ARMS)):
                yield e, "full", w, m, p
    yield from control


def assignment(root, kind, w, m, p):
    if kind == "check":
        return ["check"], [], set()
    _, _, _, orders, bids, invalid = root
    a = [i % 4 for i in orders[p if p in orders else "new"] if i//4 == w]
    if kind == "probe":
        # Probes carry placeholders for A load. Only bit four has outcome semantics.
        return ["slot" + str(i) for i in range(4)]+["B"], list(range(len(a)))+[4], {4}
    names = ["A" + str(w*4+i) for i in range(4)] + ["B" + str(j) for j in range(m)]
    b = [j+4 for j in bids if j < m]
    queue = a+b if p in ("old", "new", "reserve") else b+a
    return names, queue, {i for i, item in enumerate(names) if item in invalid}


def bits(indices):
    return sum(2**i for i in indices)


def release(arm, n, q, bad, completed):
    """Set of permitted evidence computed from the reviewed prefix, not logged bits."""
    if arm == "hold":
        return set()
    if arm == "closed" and completed < len(q):
        return set()
    permitted = set(range(n)) - (set(q[:completed]) & bad)
    if arm == "selective":
        permitted -= set(q[completed:])
    return permitted


def verify_snapshot(row, k, arm, n, q, bad):
    reason = ("snapshot or receipt", k, arm)
    start, end, done, service, used, children = [int(row[s]) for s in
        ("read_start", "read_end", "receipt_ns", "served_ns", "used", "children")]
    require(5_000_000 <= start <= end <= done and service >= 0, reason)
    stamps = [tuple(map(int, part.split(":"))) for part in row["snapshots"].split()]
    require(len(stamps) == len(q), reason)
    for j, (lo, hi, state) in enumerate(stamps):
        require((stamps[j-1][1] if j else 0) <= lo <= hi <= service, reason)
        require(state == bits(release(arm, n, q, bad, j+1)), reason)
    # The reader might see either state when a publication overlaps the read.
    low = sum(hi < start for lo, hi, state in stamps)
    high = sum(lo <= end for lo, hi, state in stamps)
    allowed = [release(arm, n, q, bad, j) for j in range(low, high+1)]
    require(any(bits(s) == used for s in allowed), reason)
    visible = {i for i in range(n) if used & (1 << i)}
    require(children == len(visible), reason)
    if arm in ("closed", "selective"):
        require(not (visible & bad & set(q)), reason)
        if arm == "closed" and high < len(q):
            require(not visible and not children and row["receipt"] == "-", reason)
    jobs = [(k+1)*(i+7)*(i+7) for i in sorted(visible)]
    digest = hashlib.sha256(f"({k}, {used}, {jobs})".encode()).hexdigest() if jobs else "-"
    require(row["receipt"] == digest, reason)
    return visible


def check_shadow(file, roots, full, probes):
    covered = set()
    for row in table(file):
        e, p = int(row["episode"]), row["arm"]
        require((e, p) not in covered, "duplicate shadow row")
        covered.add((e, p))
        w, demand, split = roots[e][:3]
        invalid, missed, valid, done = full[e, 4, p]
        require(set(row["mandatory"].split()) == invalid and set(row["missed"].split()) == missed,
                ("shadow membership", e, p))
        tested = int(demand and p in ("old", "new"))
        obs = [probes[e, p, b] for b in range(6)] if tested else [0]*6
        expected = [split, demand, done, valid, tested, sum(obs), obs[w]]
        require(expected == [int(row[s]) for s in
                ("split", "critical", "done", "valid", "eligible", "drill_hits", "linked_hits")],
                ("shadow metrics", e, p))
    require(len(covered) == len(roots)*len(ARMS), "incomplete shadow input")


def audit(tag, roots, directory, shadow=None):
    meta = json.loads((directory / "ENV.json").read_text())
    require(len(set(meta["cpu"])) == 6, "lane cores")
    readers = []
    for j in range(3):
        path = directory / f"lane{j}.csv"
        readers.append(table(path if path.exists() else path.with_suffix(".csv.gz")))
    full, probes = {}, {}
    checks = 0
    for k, (e, kind, w, m, arm) in enumerate(plan(roots, tag)):
        i = e % 3
        row = next(readers[i])
        facts = [row["kind"], row["arm"]] + [int(row[x]) for x in ("seq","lane","episode","wave","fan")]
        require(facts == [kind, arm, k, i, e, w, m], ("assignment", k, facts))
        names, q, bad = assignment(roots[e], kind, w, m, arm)
        require(list(map(int, row["queue"])) == q and int(row["count"]) == len(names)
                and int(row["bad"]) == bits(bad), ("queue, labels or counts", k))
        used = verify_snapshot(row, k, arm, len(names), q, bad)
        if kind == "full":
            full[e,m,arm] = ({names[i] for i in bad}, {names[i] for i in bad & used},
                             len(names)-len(bad), len(used - bad))
        elif kind == "probe":
            probes[e,arm,w] = int(4 in used)
        else:
            checks += 1
    require(all(next(stream, None) is None for stream in readers), "extra clock records")
    linked = [e for e, root in enumerate(roots) if root[1]]
    require(checks == 48 and len(full) == len(roots)*21 and len(probes) == len(linked)*12
            and meta["trials"] == len(full)+len(probes)+checks, "clock coverage")
    if shadow:
        check_shadow(shadow, roots, full, probes)
    print(f"{tag}: verified {len(roots)} roots, {len(probes)} probes, {len(full)} end-to-end trials, {checks} controls.")
    u = {p:sum(probes[e,p,w] for e in linked for w in range(6)) for p in ("old","new")}
    h = {p:sum(probes[e,p,roots[e][0]] for e in linked) for p in ("old","new")}
    D = (6*(h["new"] - h["old"]) - (u["new"] - u["old"]))/(6*len(linked))
    print(f"  U old/new counts {u['old']}/{u['new']} over {6*len(linked)} per arm")
    print(f"  H old/new counts {h['old']}/{h['new']} over {len(linked)} per arm. D = {D*100:.6f} pp.")
    def collect(p):
        mandatory, used = set(), set()
        valid = done = 0
        for e in range(len(roots)):
            b, v, total, n = full[e,4,p]
            mandatory.update((e,x) for x in b)
            used.update((e,x) for x in v)
            valid += total
            done += n
        return mandatory, used, valid, done
    baseline, old, valid, old_done = collect("old")
    first = collect("first")[1]
    for p in ("first", "selective", "closed"):
        b, used, total, done = collect(p)
        require(b == baseline and valid == total and old_done > 0, "unequal exposure denominator")
        print(f"  m=4 {p}: invalid {len(used)}/{len(b)}, new vs old {len(used-old)}, "
              f"new vs first {len(used-first)}, valid {done}/{valid} vs old {old_done}, "
              f"ID_gate={not (used-old)}, throughput_gate={100*done >= 98*old_done}")
    diff = len(collect("selective")[1]) - len(first)
    print(f"  m=4 selective minus first = {diff*100/len(baseline):.6f} pp. No interval test in this audit.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    parser.add_argument("--stage", choices=("dev","test","both"), default="both")
    parser.add_argument("--clock", type=Path)
    parser.add_argument("--outputs", type=Path)
    parser.add_argument("--records", type=Path)
    parser.add_argument("--shadow", action="store_true", help="Also check test rows against O5 input")
    args = parser.parse_args()
    output = args.outputs or args.root / "outputs"
    score = panel_scores(args.records or args.root / "panel" / "records", output / "profiles.csv")
    for tag in (("dev","test") if args.stage == "both" else [args.stage]):
        roots = evidence(output, tag, score)
        audit(tag, roots, (args.clock or args.root/"clock") / tag,
              output/"shadow_input.csv" if args.shadow and tag=="test" else None)


if __name__ == "__main__":
    main()
