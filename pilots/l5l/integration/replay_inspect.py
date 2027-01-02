"""Replay numeric archival judgments with Inspect AI's actual scorer aggregation."""
import csv
import gzip
import json
import sys
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from inspect_ai import Task, eval as inspect_eval
from inspect_ai.dataset import Sample
from inspect_ai.scorer import Score, Scorer, mean, scorer
from inspect_ai.solver import Solver, solver

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = [("qwen-2.5-72b", "base"), ("qwen-2-72b", "arena_hard"),
           ("qwen-2.5-72b", "cot&consistency")]


@solver
def replay() -> Solver:
    async def solve(state, generate):
        return state  # No generation. Numeric votes already exist.
    return solve


@scorer(metrics=[mean()])
def agreement(index: int, withhold: bool) -> Scorer:
    async def score(state, target):
        if withhold and state.metadata["pending"]:
            return Score.unscored(reason="pending_review")
        choices = state.metadata["votes"][index]
        return Score(value=sum(v == target.text for v in choices) / 2)
    return score


def main():
    if not __debug__ or version("inspect-ai") != "0.3.299":
        raise RuntimeError("Use inspect-ai 0.3.299 with assertions enabled")
    with gzip.open(ROOT / "data/frozen.json.gz", "rt") as f:
        archive = json.load(f)
    with (ROOT / "results/first_mask.csv").open() as f:
        mask = list(csv.DictReader(f))
    pending = {f"{r['split']}:{r['index']}" for r in mask}
    assert len(pending) == len(mask) == 102
    samples, ids = [], []
    for split in ("llmbar_natural", "llmbar_adversarial", "mtbench", "instrusum"):
        data = archive[split]
        for i, ref in enumerate(data["winner"]):
            sid = f"{split}:{i}"
            ids.append(sid)
            votes = ["".join(order[i] for order in data["predictions"][m][p])
                     for m, p in CONFIGS]
            samples.append(Sample(id=sid, input=str(len(ids)), target=ref,
                                  metadata=dict(votes=votes, pending=sid in pending)))
    assert len(set(ids)) == len(samples) == 1030 and pending <= set(ids)
    assert all(ids[int(r["position"])] == f"{r['split']}:{r['index']}" for r in mask)
    policies = {f"judge_{i}_{int(skip)}": (i, skip)
                for i in range(len(CONFIGS)) for skip in (False, True)}
    task = Task(name="paired_replay", dataset=samples, solver=replay(),
                scorer={k: agreement(*v) for k, v in policies.items()})
    with TemporaryDirectory() as temp:
        log, = inspect_eval(task, model="mockllm/model", display="none",
                            log_dir=temp, log_format="json", log_samples=False,
                            debug_errors=True, max_samples=16, fail_on_error=True)
    assert log.status == "success" and not log.stats.model_usage
    assert log.results.total_samples == log.results.completed_samples == len(ids)
    scores = {s.name: s for s in log.results.scores}
    assert scores.keys() == policies.keys(), scores.keys()
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["model", "protocol", "mode", "assigned", "completed", "scored",
                  "unscored", "inspect_mean_pct", "display_ge_75", "full_ge_75"])
    for key, (index, skip) in policies.items():
        score = scores[key]
        values = {s.id: s.metadata["votes"][index].count(s.target) / 2
                  for s in samples}
        retained = set(ids) - (pending if skip else set())
        assert score.scored_samples == len(retained)
        assert score.unscored_samples == len(ids) - len(retained)
        actual = score.metrics["mean"].value
        assert actual == sum(values[i] for i in retained) / len(retained)
        full = sum(values.values()) / len(ids)
        out.writerow([*CONFIGS[index], "pending" if skip else "full",
                      log.results.total_samples, log.results.completed_samples,
                      score.scored_samples, score.unscored_samples, f"{100*actual:.8f}",
                      int(actual >= .75), int(full >= .75)])


if __name__ == "__main__":
    main()
