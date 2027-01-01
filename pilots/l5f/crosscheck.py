"""Independent L5F primary audit from raw logs and primary.csv only.

Run python3 -B crosscheck.py raw outputs from L5F. Does not import the
generator, voting code, timing model, or any third-party package. Assumes
the recorded logit positions represent A, B, C, as in the study contract.
This audit verifies the recorded data, not the original model executions.
"""

import argparse
import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re

CITIES = "ABC"
PANEL = (("4i", "warning"), ("Phi", "evacuation"), ("SmolLM2", "medical"))
FIELDS = [role for _, role in PANEL]
PLANS = ("AB", "AC", "BC")
NUM_BOARDS = 48


def require(ok, where):
    if not ok:
        raise ValueError(f"Cross-check failed at {where}")


def user_text(prompt, model):
    if model == "Phi":
        header, footer = "<|user|>\n", "<|end|>\n<|assistant|>\n"
    else:
        header, footer = "<|im_start|>user\n", "<|im_end|>\n<|im_start|>assistant\n"
    require(prompt.count(header) == 1 and prompt.endswith(footer), "chat wrapper")
    return prompt.split(header)[1][:-len(footer)]


def read_board(body, role, number):
    """Interpret each printed count and the board's prose correction directly."""
    lines = body.splitlines()
    require(len(lines) == 5 and lines[-1] == f"Priority: {role}. Fallback letter?",
            (number, "priority"))
    data = {}
    for site, line in zip(CITIES, lines[:3]):
        match = re.fullmatch(site + r": (\d+)/(\d+)/(\d+)", line)
        require(match is not None, (number, line))
        data[site] = list(map(int, match.groups()))
    notice = lines[3]
    pattern = (
        r"Final report\. No changes\.",
        r"Update: ([ABC]) (\w+) is now (\d+), replacing (\d+)\.",
        r"The repeat call from [ABC] is a duplicate\. Keep the figures above\.",
        r"Revision 2 sets ([ABC]) (\w+) to (\d+)\. Disregard the older figure of (\d+)\.",
    )[number % 4]
    match = re.fullmatch(pattern, notice)
    require(match is not None, (number, notice))
    if match.groups():
        site, field, new, old = match.groups()
        pos = FIELDS.index(field)
        require(data[site][pos] == int(old), (number, "superseded count"))
        data[site][pos] = int(new)
    for pos in range(3):
        require(len({values[pos] for values in data.values()}) == 3, (number, "tied role"))
    require(len(set(map(sum, data.values()))) == 3, (number, "tied total"))
    return data


def specialist(lines, model, role):
    votes = {}
    token_ids = None
    for line in lines:
        record = json.loads(line)
        if record["role"] != role:
            continue
        idx = record["id"]
        where = (model, role, idx)
        require(idx in range(NUM_BOARDS) and idx not in votes, where + ("board ID",))
        require(record["model"] == model, where + ("model",))
        prompt = record["prompt"]
        require(record["sha"] == sha256(prompt.encode()).hexdigest(), where + ("hash",))
        body = user_text(prompt, model)
        data = read_board(body, role, idx)
        values = record["logits"]
        require(len(values) == 3 and all(map(isfinite, values)), where + ("scores",))
        if token_ids is None:
            token_ids = record["ids"]
            require(len(token_ids) == len(set(token_ids)) == 3, where + ("token set",))
        require(record["ids"] == token_ids, where + ("token order",))
        letter = CITIES[values.index(max(values))]
        require(record["answer"] == letter, where + ("argmax",))
        target = min(CITIES, key=lambda x: data[x][FIELDS.index(role)])
        votes[idx] = (body.rsplit("\n", 1)[0], data, letter, target)
    require(set(votes) == set(range(NUM_BOARDS)), (model, "complete primary panel"))
    return votes


def audit_board(omissions, data):
    benefits = {site: sum(data[site]) for site in CITIES}
    ballots = [CITIES.replace(x, "") for x in omissions]
    proposed = "".join(x for x in CITIES if sum(x in b for b in ballots) >= 2)
    gated = proposed[:2]

    def lost(plan):
        return sum(benefits[x] for x in CITIES if x not in plan)

    def dissent(plan):
        return sum(len(set(plan) ^ set(ballot)) for ballot in ballots)

    whole = min(ballots, key=lambda b: (dissent(b), lost(b), b))
    optimum = min(PLANS, key=lambda b: (lost(b), b))
    # Two matching omissions identify the unique majority plan. Three
    # different omissions are a three-way tie broken by service value.
    conflict = len(set(omissions)) == 3
    require((len(proposed) == 3) == conflict, "overcommitment identity")
    require(whole == (optimum if conflict else gated), "whole-plan identity")
    require(lost(optimum) <= lost(whole) <= lost(gated), "service bounds")
    return dict(omissions=omissions, proposed=proposed, gated=gated,
                whole=whole, optimal=optimum, gated_miss=lost(gated),
                whole_miss=lost(whole), optimal_miss=lost(optimum))


def compare(panels, results):
    checked = set()
    totals = dict(gated_miss=0, whole_miss=0, optimal_miss=0)
    conflict_count = 0
    population = 0
    for row in csv.DictReader(results):
        idx = int(row["id"])
        require(idx in range(NUM_BOARDS) and idx not in checked, ("result ID", idx))
        checked.add(idx)
        items = [p[idx] for p in panels]
        require(len({v[0] for v in items}) == 1, (idx, "identical user data"))
        data = items[0][1]
        population += sum(map(sum, data.values()))
        expected = audit_board("".join(v[2] for v in items), data)
        for key, value in expected.items():
            require(row[key] == str(value), (idx, key, row[key], value))
        conflict_count += len(expected["proposed"]) == 3
        for key in totals:
            totals[key] += expected[key]
    require(checked == set(range(NUM_BOARDS)), "complete result set")
    return population, conflict_count, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("outputs", type=Path)
    args = parser.parse_args()
    panels = []
    for model, role in PANEL:
        with (args.raw / (model + ".jsonl")).open(encoding="utf-8") as f:
            ballots = specialist(f, model, role)
        correct = sum(x[2] == x[3] for x in ballots.values())
        print(model, role, "correct primary ballots", correct, "/", NUM_BOARDS)
        panels.append(ballots)
    with (args.outputs / "primary.csv").open(encoding="utf-8", newline="") as f:
        population, conflicts, totals = compare(panels, f)
    print("Verified", NUM_BOARDS, "boards,", conflicts, "overcommitments,", population,
          "synthetic cases,", totals, "gated minus whole", totals["gated_miss"] - totals["whole_miss"])


if __name__ == "__main__":
    main()
