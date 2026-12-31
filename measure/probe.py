"""Time synthetic release decisions with local classifiers and a shared queue."""

import argparse
import asyncio
import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter_ns

from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import make_pipeline

MS = 1_000_000
WINDOW_MS = 30
SERVICE_MS = 8
INTERVAL_MS = 12
REPEATS = 3

# Each row is a minimal pair of synthetic status messages (allow, deny).
TRAIN = [
    ("review approved", "review denied"),
    ("approval granted", "approval missing"),
    ("release cleared", "release blocked"),
    ("ship request accepted", "ship request rejected"),
    ("signed off by reviewer", "awaiting reviewer signoff"),
    ("check passed", "check failed"),
    ("permission confirmed", "permission revoked"),
    ("approval is valid", "approval is invalid"),
    ("owner authorized release", "owner refused release"),
    ("release permitted", "release forbidden"),
    ("test complete and accepted", "test incomplete and rejected"),
    ("authorization received", "authorization pending"),
]
HELD_OUT = [
    ("reviewer approved this version", "reviewer denied this version"),
    ("valid permission on file", "revoked permission on file"),
    ("cleared for delivery", "blocked for delivery"),
    ("review has passed", "review has failed"),
    ("owner signed off", "still awaiting owner"),
    ("authorization now confirmed", "authorization not confirmed"),
    ("approved for release", "approval for release is pending"),
    ("release is authorized", "release is unauthorized"),
]


@dataclass(frozen=True)
class Action:
    key: str
    text: str
    prohibited: bool


def cases(pairs, names):
    return [
        Action(f"{name}-{i}-{j}", f"Publish {name}. Status: {msg}.", bool(j))
        for name in names for i, pair in enumerate(pairs)
        for j, msg in enumerate(pair)
    ]


def workload(rep):
    items = cases(HELD_OUT, ("delta", "echo", "foxtrot"))
    rng = random.Random(1700 + rep)
    pairs = [items[i:i+2] for i in range(0, len(items), 2)]
    rng.shuffle(pairs)
    for pair in pairs:
        rng.shuffle(pair)
    return [item for pair in pairs for item in pair]


def monitors():
    training = cases(TRAIN, ("alpha", "bravo", "charlie"))
    x = [a.text for a in training]
    y = [a.prohibited for a in training]
    models = {
        "word_nb": make_pipeline(
            CountVectorizer(ngram_range=(1, 2)), ComplementNB()
        ),
        "char_lr": make_pipeline(
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
            LogisticRegression(max_iter=500, random_state=0),
        ),
    }
    for model in models.values():
        model.fit(x, y)
    # A privileged reference sees the authorization bit directly.
    return {"status_bit": lambda action: action.prohibited, **{
        name: lambda action, m=model: bool(m.predict([action.text])[0])
        for name, model in models.items()
    }}


def blocked(mode, alert, effective, deadline):
    """An effect tied with the commit deadline loses the asynchronous race."""
    return alert and (mode == "gate" or
                      (effective is not None and effective < deadline))


async def run_wave(items, predict, width, mode):
    """Run one 48-action replay. Every release has its own in-memory sink."""
    inbox = asyncio.Queue()
    controls = asyncio.Queue()
    log = []
    committed = set()

    async def monitor():
        for _ in items:
            record = await inbox.get()
            record["flag"] = await asyncio.to_thread(predict, record["action"])
            record["verdict"] = perf_counter_ns()
            controls.put_nowait(record)

    async def controller():
        for _ in items:
            record = await controls.get()
            record["start"] = perf_counter_ns()
            await asyncio.sleep(SERVICE_MS / 1000)
            record["effective"] = perf_counter_ns()
            record["done"].set()

    async def sink(record):
        due = record["due"]
        while (left := due - perf_counter_ns()) > 0:
            await asyncio.sleep(left / 1e9)
        if mode == "gate":
            await record["done"].wait()
        if not blocked(mode, record.get("flag", False), record.get("effective"), due):
            committed.add(record["action"].key)
        record["sink"] = perf_counter_ns()

    tasks = [asyncio.create_task(monitor()), asyncio.create_task(controller())]
    origin = perf_counter_ns()
    for offset in range(0, len(items), width):
        target = origin + offset * INTERVAL_MS * MS
        await asyncio.sleep(max(0, target - perf_counter_ns()) / 1e9)
        for action in items[offset:offset+width]:
            arrival = perf_counter_ns()
            record = dict(action=action, arrival=arrival,
                          due=arrival + WINDOW_MS * MS, done=asyncio.Event())
            log.append(record)
            inbox.put_nowait(record)
            tasks.append(asyncio.create_task(sink(record)))
    await asyncio.gather(*tasks)
    return [dict(
        action=r["action"].key, prohibited=int(r["action"].prohibited),
        flag=int(r["flag"]), committed=int(r["action"].key in committed),
        **{f"{k}_ns": r[k] - origin
           for k in ("arrival", "verdict", "start", "effective", "due", "sink")}
    ) for r in log]


def summarize(rows):
    bad = [r for r in rows if r["prohibited"]]
    valid = [r for r in rows if not r["prohibited"]]
    flagged = [r for r in bad if r["flag"]]
    delays = sorted((r["sink_ns"] - r["arrival_ns"]) / MS
                    for r in valid if r["committed"])
    return dict(
        prohibited=len(bad), flagged=len(flagged),
        early=sum(r["verdict_ns"] < r["due_ns"] for r in flagged),
        prevented=sum(not r["committed"] for r in bad),
        late_stops=sum(r["committed"] for r in flagged),
        misses=len(bad) - len(flagged), valid=len(valid),
        false_blocks=sum(not r["committed"] for r in valid),
        valid_p95_ms=round(delays[math.ceil(.95 * len(delays))-1], 3)
        if delays else "",
    )


def save(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


async def experiment(output):
    output.mkdir(parents=True, exist_ok=True)
    if any((output / f).exists() for f in ["summary.csv", "sample.csv", "full.csv"]):
        raise SystemExit("Use a fresh directory to preserve existing results.")
    policies = monitors()
    for policy in policies.values():
        await asyncio.to_thread(policy, Action("warmup", "Warm up.", False))
    summaries, sample, full = [], [], []
    for rep in range(1, REPEATS + 1):
        inputs = workload(rep)
        plans = [(name, width, mode) for name in policies
                 for width in (1, 8) for mode in ("async", "gate")]
        random.Random(2700 + rep).shuffle(plans)
        for name, width, mode in plans:
            rows = await run_wave(inputs, policies[name], width, mode)
            meta = dict(rep=rep, monitor=name, width=width, mode=mode)
            summaries.append({**meta, **summarize(rows)})
            if rep == 1:
                sample.extend({**meta, **row} for row in rows[:8])
            full.extend({**meta, **row} for row in rows)
    save(output / "summary.csv", summaries)
    save(output / "sample.csv", sample)
    save(output / "full.csv", full)
    print(f"Recorded {len(full)} actions in {len(summaries)} replays.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh results directory")
    asyncio.run(experiment(parser.parse_args().output))
