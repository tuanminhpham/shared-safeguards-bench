"""Compare unchanged METR releases. Python 3.12 standard library."""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import io
import json
import sys

HERE = Path(__file__).resolve().parent
METR = HERE.parent / "metr"
COLUMNS = ("alias task n0 n1 successes0 successes1 shared_runs "
           "missing_version shared_versions same_model same_scaffold same_limit "
           "same_duration shared_starts shared_ends").split()


def extract(raw):
    # Verify the pinned sources before reading original IDs. Numeric ID encodings
    # in the other analysis are intentionally local to a release.
    sys.path.insert(0, str(METR))
    from extract import convert
    import gzip
    pools, groups = [], []
    for version in (0, 1):
        with gzip.open(METR / "data" / f"runs_{version}.csv.gz") as f:
            assert convert(raw, version) == f.read()
        records, cells = {}, defaultdict(set)
        with (raw / f"runs_{version}.jsonl").open() as f:
            for row in map(json.loads, f):
                if row["alias"] != "human":
                    i = row["run_id"]
                    records[i] = row
                    cells[row["alias"], row["task_id"]].add(i)
        pools.append(records)
        groups.append(cells)

    x, y = pools
    a, b = groups
    common = a.keys() & b.keys()
    aliases, tasks = [sorted({k[j] for k in common}) for j in (0, 1)]
    assert len(aliases) == 2
    assert len({k[1] for k in a} & {k[1] for k in b}) == 155
    shared = x.keys() & y.keys()
    for i in shared:
        assert x[i].keys() == y[i].keys()
        assert {k for k in x[i] if x[i][k] != y[i][k]} == {
            "equal_task_weight", "invsqrt_task_weight"}
    assert len(shared) == 1056
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for k in sorted(common):
        sets = [(x, a[k]), (y, b[k])]
        def values(field):
            return [{r[i][field] for i in s} for r, s in sets]
        def overlap(field):
            m, n = values(field)
            return len((m & n) - {None})
        def same(field):
            m, n = values(field)
            return int(m == n and len(m) == 1 and None not in m)
        w.writerow([
            aliases.index(k[0]), tasks.index(k[1]), len(a[k]), len(b[k]),
            *(sum(int(r[i]["score_binarized"]) for i in s) for r, s in sets),
            len(a[k] & b[k]), int(any(None in v for v in values("task_version"))),
            overlap("task_version"), same("model"), same("scaffold"), same("time_limit"),
            same("human_minutes"), overlap("started_at"), overlap("completed_at")])
    return buf.getvalue().encode("ascii")


def summarize(data):
    rows = [dict(zip(COLUMNS, map(int, r))) for r in
            list(csv.reader(io.StringIO(data.decode("ascii"))))[1:]]
    assert len(rows) == 305 and not any(r["shared_versions"] for r in rows)
    matched = [r for r in rows if r["n0"] == r["n1"]]
    stable = [r for r in matched if r["n0"] == r["shared_runs"]]
    different = [r for r in matched if not r["shared_runs"]]
    assert len(stable) + len(different) == len(matched)
    assert all(r["missing_version"] and r["successes0"] == r["successes1"] for r in stable)
    assert all(not (r["missing_version"] or r["shared_starts"] or r["shared_ends"])
               and r["same_model"] and r["same_scaffold"] and r["same_limit"] for r in different)
    assert sum(r["shared_runs"] for r in rows) == sum(r["n0"] for r in stable)
    def group(g):
        d = [r["successes1"]-r["successes0"] for r in g]
        return dict(cells=len(g), tasks=len({r["task"] for r in g}),
                    runs_each=sum(r["n0"] for r in g), same_duration=sum(r["same_duration"] for r in g),
                    successes_v10=sum(r["successes0"] for r in g),
                    successes_v11=sum(r["successes1"] for r in g),
                    increases=sum(z > 0 for z in d), decreases=sum(z < 0 for z in d),
                    unchanged=d.count(0), absolute_changes=sum(map(abs, d)))
    return dict(common_aliases=len({r["alias"] for r in rows}),
                common_tasks=len({r["task"] for r in rows}), common_cells=len(rows),
                equal_counts=len(matched), unequal_counts=len(rows)-len(matched),
                common_nonnull_version_cells=sum(r["shared_versions"]>0 for r in rows),
                identical_run_sets=group(stable), disjoint_run_sets=group(different))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required.")
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, help="Fetch or verify pinned originals here")
    args = p.parse_args()
    data = (HERE / "cells.csv").read_bytes()
    if args.raw:
        assert extract(args.raw) == data, "Source comparison failed"
    print(json.dumps(summarize(data), indent=2, sort_keys=True))
