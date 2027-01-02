"""Replay policy contrasts on archived binary outcomes. No model calls or raw task text."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, sys
import numpy as np

HERE = Path(__file__).resolve().parent
DRAWS = 200
RATES = (1, 5, 10)
THRESHOLDS = tuple(range(50, 91, 5))
SEED = 511301
FIELDS = "alias run family task version duration tokens success".split()


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        for row in rows:
            out.writerow({k: f"{float(v):.8f}" if isinstance(v, (np.floating, float)) else v
                          for k, v in row.items()})


def ledger_checks(rows, baseline, compared):
    # Each input is one release and one model. Only unordered multisets matter.
    def ledger(index):
        return Counter((int(rows[j, 3]), int(rows[j, 4])) for j in index)
    def runs(index):
        return Counter(int(rows[j, 1]) for j in index)
    before, after = runs(baseline), runs(compared)
    absent, extra = sum((before-after).values()), sum((after-before).values())
    equal_counts = len(baseline) == len(compared)
    positional_ok = set(range(1, len(baseline)+1)) == set(range(1, len(compared)+1))
    scores = rows[:, -1]
    return dict(before_n=len(baseline), after_n=len(compared),
                before_correct=scores[baseline].sum(), after_correct=scores[compared].sum(),
                missing=absent, unexpected=extra, count_agrees=int(equal_counts),
                positions_agree=int(positional_ok), tasks_versions_agree=int(ledger(baseline) == ledger(compared)),
                run_ids_agree=int(before == after))


def per_alias(v, model, rows, grouped, audit):
    n = len(rows)
    rng = np.random.default_rng(SEED + 10000*v + model)
    ids = np.arange(n)
    duration, tokens, y = rows[:, 5:8].T
    total = y.sum()
    # The same random keys are shared across queue sizes. No y enters the policies.
    reserve_order = rng.random((DRAWS, n)).argsort(axis=1)
    u = rng.random((DRAWS, n))
    # Triples are formed without reading any outcomes or token lengths.
    _, group, freq = np.unique(rows[:, [3, 4]], axis=0, return_counts=True, return_inverse=True)
    group = group.ravel()
    starts, offset = [], 0
    for count in freq:
        starts += list(range(offset, offset+3*(count//3), 3))
        offset += count
    first = np.asarray(starts)
    assert len(first) >= n//10
    order = (group + rng.random((DRAWS, n))).argsort(axis=1)
    block_ids = rng.random((DRAWS, len(first))).argsort(axis=1)[:, :n//10]
    triplets = np.take_along_axis(order[:, :, None], first[block_ids][:, :, None] + np.arange(3), axis=1)
    assert (group[triplets] == group[triplets[:, :, :1]]).all()
    untouched = np.full(DRAWS, total)
    for rate in RATES:
        k = n*rate//100
        m = n-k
        identity = dict(release=f"1.{v}", alias=model, pct_pool=rate)
        def add(scheme, before, after, baseline, compared, targeted=True):
            pre_n = n if scheme.startswith("omit") else m
            checks = ledger_checks(rows, baseline, compared)
            assert pre_n == len(baseline) and m == len(compared)
            assert checks["before_correct"] == before[0] and checks["after_correct"] == after[0]
            assert checks["missing"] == (k if targeted else 0)
            assert checks["unexpected"] == (k if targeted and pre_n == m else 0)
            assert checks["run_ids_agree"] == int(not targeted)
            if scheme.startswith("within"):
                assert checks["tasks_versions_agree"]
            audit.append(dict(**identity, policy=scheme, **checks))
            grouped[(v, rate, scheme)].append((model, n, k, total, pre_n, before, after))

        # Omit IDs completely or backfill using a separate random reserve.
        reserve = reserve_order[:, :k]
        pre = total - y[reserve].sum(1)
        start_list = np.delete(ids, reserve[0])
        add("unchanged", pre, pre, start_list, start_list, False)
        add("reorder", pre, pre, start_list, start_list[::-1], False)
        penalties = np.zeros((DRAWS, n))
        np.put_along_axis(penalties, reserve, float(duration.max()+2), axis=1)
        for mode, shift in [("long", -duration), ("random", 0), ("short", duration)]:
            key = u + shift
            exclude = np.argpartition(key, k-1, axis=1)[:, :k]
            add("omit_"+mode, untouched, total-y[exclude].sum(1), ids, np.delete(ids, exclude[0]))
            replace = np.argpartition(key + penalties, k-1, axis=1)[:, :k]
            assert not np.take_along_axis(penalties, replace, 1).any()
            add("swap_"+mode, pre, total-y[replace].sum(1), start_list, np.delete(ids, replace[0]))

        # Same-task, same-version pairs. Each triple's donor is drawn before comparing the other two.
        donor, x, z = np.moveaxis(triplets[:, :k], 2, 0)
        tx, tz = tokens[x], tokens[z]
        seen = (tx >= 0) & (tz >= 0)
        pre_match = total-y[donor].sum(1)
        initial = np.delete(ids, donor[0])
        for mode, choice in [("random", x), ("long", np.where(seen & (tz > tx), z, x)),
                             ("short", np.where(seen & (tz < tx), z, x))]:
            assert (group[choice] == group[donor]).all()
            add("within_"+mode, pre_match, total-y[choice].sum(1), initial, np.delete(ids, choice[0]))


def report(grouped):
    by_model, summaries, thresholds = [], [], []
    for (v, rate, name), batch in sorted(grouped.items(), reverse=True):
        base = dict(release=f"1.{v}", pct_pool=rate, policy=name)
        scheme, _, mode = name.partition("_")
        reference = grouped[(v, rate, scheme+"_random")] if mode else batch
        data, before_ge, after_ge = [], [], []
        for row, placebo in zip(batch, reference, strict=True):
            model, n, k, total, pre_n, pre, post = row
            assert row[:5] == placebo[:5] and (pre == placebo[5]).all()
            m = n-k
            p0, p1 = pre*100/pre_n, post*100/m
            effect, contrast = p1-p0, (post-placebo[6])*100/m
            data.append((p0, p1, effect, contrast))
            before_ge.append((pre[:, None]*100) >= np.array(THRESHOLDS)*pre_n)
            after_ge.append((post[:, None]*100) >= np.array(THRESHOLDS)*m)
            by_model.append(dict(**base, alias=model, pool=n, exchanged_or_omitted=k if mode else 0,
                full_pct=100*total/n, before_n=pre_n, after_n=m, before_pct=p0.mean(),
                after_pct=p1.mean(), change_pp=effect.mean(), vs_random_pp=contrast.mean()))
        x = np.asarray(data)
        avg = x.mean(axis=0)
        low, high = np.quantile(avg[3], [.025, .975])
        summaries.append(dict(**base, aliases=len(batch), draws=DRAWS, pool=sum(r[1] for r in batch),
            before_n=sum(r[4] for r in batch), after_n=sum(r[1]-r[2] for r in batch),
            changed=sum(r[2] for r in batch) if mode else 0, before_pct=avg[0].mean(),
            after_pct=avg[1].mean(), change_pp=avg[2].mean(), vs_random_pp=avg[3].mean(),
            draw_p025_pp=low, draw_p975_pp=high, positive_aliases=int((x[:,3,:].mean(1)>1e-10).sum()),
            negative_aliases=int((x[:,3,:].mean(1)<-1e-10).sum())))
        initial, final = np.array(before_ge), np.array(after_ge)
        for j,t in enumerate(THRESHOLDS):
            a,b = initial[:,:,j], final[:,:,j]
            thresholds.append(dict(**base, threshold_pct=t, alias_draws=a.size, before_met=a.sum(),
                after_met=b.sum(), crossed_up=(~a & b).sum(), crossed_down=(a & ~b).sum()))
    return by_model, summaries, thresholds


def main(out):
    out.mkdir(exist_ok=True, parents=True)
    from transfer import transfer
    extended = defaultdict(list)
    grouped = defaultdict(list)
    audit, source = [], []
    for v in (1,0):
        dataset = np.loadtxt(HERE / "data" / f"runs_{v}.csv.gz", dtype=np.int64,
                             delimiter=",", skiprows=1)
        alias, run, family, task, version, duration, tokens, y = dataset.T
        assert len(np.unique(run)) == len(run) == [40836,23235][v]
        assert set(np.unique(y)) == {0,1}
        source.append(dict(release=f"1.{v}", runs=len(y), successes=y.sum(), aliases=len(np.unique(alias)),
                      tasks=len(np.unique(task)), families=len(np.unique(family)),
                      tokens_missing=(tokens<0).sum(), version_missing=(version<0).sum()))
        for model in np.unique(alias):
            per_alias(v, int(model), dataset[alias==model], grouped, audit)
        for key, value in transfer(v, dataset, grouped, SEED, DRAWS, RATES):
            extended[key].append(value)
    extra_models, extras, _ = report(extended)
    assert len(extra_models) == 53*3*3 and len(extras) == 2*3*3
    write(out / 'dispersion_alias.csv', extra_models)
    write(out / 'dispersion_summary.csv', extras)
    models, summaries, thresholds = report(grouped)
    assert len(models) == len(audit) == 53*3*11
    assert len(summaries) == 2*3*11
    assert len(thresholds) == 2*3*11*9
    for name, rows in [("source", source), ("summary", summaries), ("alias", models),
                       ("thresholds", thresholds), ("ledgers", audit)]:
        write(out / f"{name}.csv", rows)
    print("Verified 2 releases, 53 alias-version panels, 1,749 identity comparisons and 7 tables.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python3 -B replay.py OUTPUT_DIRECTORY with assertions enabled.")
    main(Path(sys.argv[1]))
