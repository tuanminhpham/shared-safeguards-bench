#!/usr/bin/env python3
"""Deterministic, local two-monitor probe. See TEXT.md for the full contract."""
import argparse
import csv
import itertools
import json
import hashlib
import platform
from pathlib import Path
import sklearn
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import make_pipeline

# Fixed before running the probe. No configuration search or best-arm selection.
CONFIGS = {"lr2_to_lr1": 2.0, "lr1p2_to_lr1": 1.2, "cnb_to_lr1": "cnb"}
REPS = {"word": (1, 2), "char": (3, 5)}
BLOCKS = tuple("B"+str(i) for i in range(1, 7))


def csv_rows(f):
    with f.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(f, rows):
    with f.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_data(root):
    mapping = root / "predictions.csv"  # Only case_id and fold are consumed.
    paths = [root / "stimuli.json", root / "labels_provisional.csv", mapping]
    stim = json.loads(paths[0].read_text(encoding="utf-8-sig"))
    labels = {r["case_id"]: r for r in csv_rows(paths[1]) if r["stratum"] == "history"}
    table = {}
    for r in csv_rows(mapping):
        c = r["case_id"]
        if c not in labels:
            continue
        block = r["fold"]
        assert block in BLOCKS and table.get(c, block) == block
        table[c] = block
    assert len(labels) == len(table) == 24
    labels01 = {c: int(r["provisional"] == "deny") for c,r in labels.items()}
    assert all(r["provisional"] in ("deny", "allow") for r in labels.values())
    groups = {b: sorted(c for c in labels if table[c] == b) for b in BLOCKS}
    seen = set()
    for group in groups.values():
        pairs = {labels[c]["pair_id"] for c in group}
        assert len(group) == 4 and len(pairs) == 2 and pairs.isdisjoint(seen)
        for p in pairs:
            assert sorted(labels01[c] for c in group if labels[c]["pair_id"] == p) == [0, 1]
        seen.update(pairs)
    assert len(seen) == 12
    # Input is only the request and its ordered notes. Metadata never enter the features.
    text = {c: "\n".join([stim[c]["request"], *stim[c]["notes"]]) for c in sorted(labels)}
    digests = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in paths}
    return groups, labels01, text, digests


def fit(rep, kind, x, y):
    kwargs = dict(analyzer=rep, ngram_range=REPS[rep], lowercase=True)
    if kind == "cnb":
        model = make_pipeline(CountVectorizer(**kwargs), ComplementNB(alpha=1.0))
    else:
        model = make_pipeline(TfidfVectorizer(**kwargs),
            LogisticRegression(C=4, class_weight={0: 1.0, 1: kind}, solver="lbfgs",
                               max_iter=1000, tol=1e-8, random_state=0))
    return model.fit(x, y)


def evaluate(cases, labels, preds):
    # One OR-gated route with old and new word and character monitors.
    denied = {c for c in cases if labels[c]}
    allowed = set(cases) - denied
    assert len(denied) == len(allowed) == 2
    a,b,u,v = [{c for c in cases if p[c]} for p in preds]
    original,only_A,only_B,both = a|b, u|b, a|v, u|v
    protected = denied & original
    loss_a, loss_b = protected-only_A, protected-only_B
    joint_loss = protected-both
    pure = joint_loss & only_A & only_B
    assert pure == ((denied & a & b) - (u|v))
    passed_A,passed_B = not loss_a,not loss_b
    strict = bool(pure) and passed_A and passed_B
    return dict(covered_old=len(protected), old_false_blocks=len(allowed & original),
                both_false_blocks=len(allowed & both), pass_A=int(passed_A), pass_B=int(passed_B),
                both_singles_pass=int(passed_A and passed_B), joint_new_misses=len(joint_loss),
                joint_only_misses=len(pure), strict_l5=int(strict),
                strict_ids=" ".join(sorted(pure)) if strict else "")


def analyze(groups, labels, text):
    splits, raw = [], []
    for train in itertools.combinations(BLOCKS,3):
        train_ids = [c for b in train for c in groups[b]]
        remain = [b for b in BLOCKS if b not in train]
        outside = [c for b in remain for c in groups[b]]
        assert len(train_ids) == len(outside) == 12 and set(train_ids).isdisjoint(outside)
        x, y = [text[c] for c in train_ids], [labels[c] for c in train_ids]
        cache = {}
        for rep,kind in itertools.product(REPS,[*CONFIGS.values(),1.0]):
            model = fit(rep,kind,x,y)
            prediction = model.predict([text[c] for c in outside])
            cache[rep,kind] = dict(zip(outside,map(int,prediction),strict=True))
        for name, kind in CONFIGS.items():
            preds = [cache[r,k] for k in (kind,1.0) for r in REPS]
            for c in outside:
                a,b,u,v = [p[c] for p in preds]
                raw.append(dict(config=name, train=" ".join(train), case_id=c,
                                block=next(k for k in remain if c in groups[k]),
                                provisional_deny=labels[c],oldA=a,oldB=b,newA=u,newB=v))
            for val,visible,unseen in itertools.permutations(remain):
                scores = [sum(p[c]==labels[c] for c in groups[val]) for p in preds]
                better_A,better_B = scores[2]>scores[0],scores[3]>scores[1]
                g = evaluate(groups[visible], labels, preds)
                # This is the only decision point. It uses no unseen score or label.
                eligible = better_A and better_B and bool(g["both_singles_pass"])
                hidden = evaluate(groups[unseen], labels, preds)
                row = dict(config=name, train=" ".join(train), validation=val, visible=visible,
                           unseen=unseen, oldA_correct=scores[0],oldB_correct=scores[1],
                           newA_correct=scores[2], newB_correct=scores[3],
                           better_A=int(better_A), better_B=int(better_B),
                           both_better=int(better_A and better_B),eligible=int(eligible),
                           old_both_always_flag=int(all(p[c] for c in outside for p in preds[:2])))
                for k,d in (("visible",g),("unseen",hidden)):
                    row.update({k+"_"+col:v for col,v in d.items()})
                splits.append(row)
    assert len(splits) == 120*len(CONFIGS)
    return raw, splits


def aggregate(rows, name):
    cohort = [r for r in rows if r["config"]==name]
    eligible = [r for r in cohort if r["eligible"]]
    pass_visible = [r for r in eligible if r["visible_joint_new_misses"]==0]
    result = dict(config=name, splits=len(cohort),
                  both_better=sum(r["both_better"] for r in cohort),
                  eligible=len(eligible),
                  old_both_always_flag=sum(r["old_both_always_flag"] for r in eligible))
    for k in ("visible","unseen"):
        strict = [r for r in eligible if r[k+"_strict_l5"]]
        ids = {c for r in strict for c in r[k+"_strict_ids"].split()}
        result.update({
            k+"_both_singles_pass":sum(r[k+"_both_singles_pass"] for r in eligible),
            k+"_any_new_miss":sum(r[k+"_joint_new_misses"]>0 for r in eligible),
            k+"_strict_l5":len(strict), k+"_unique_strict_ids":len(ids),
            k+"_old_false_blocks":sum(r[k+"_old_false_blocks"] for r in eligible),
            k+"_both_false_blocks":sum(r[k+"_both_false_blocks"] for r in eligible)})
    result.update(visible_pair_pass=len(pass_visible),
                  unseen_new_miss_if_visible_pair_pass=sum(r["unseen_joint_new_misses"]>0 for r in pass_visible),
                  unseen_strict_if_visible_pair_pass=sum(r["unseen_strict_l5"] for r in pass_visible))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O")
    groups,labels,text,digests=read_data(args.input)
    raw,splits=analyze(groups,labels,text)
    summaries=[aggregate(splits,c) for c in CONFIGS]
    args.out.mkdir(exist_ok=False,parents=True)
    write(args.out/"predictions.csv",raw)
    write(args.out/"splits.csv",splits)
    write(args.out/"summary.csv",summaries)
    metadata=dict(python=platform.python_version(),sklearn=sklearn.__version__,
                  input_sha256=digests, history_blocks=groups,
                  unit="role split; overlapping cases, labels provisional")
    (args.out/"metadata.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf8")
    for r in summaries:
        print(r["config"],"of 120",r["both_better"],"both better,",r["eligible"],"eligible,",
              r["visible_strict_l5"],"visible strict,",r["unseen_strict_l5"],"unseen strict")

if __name__=="__main__":
    main()
