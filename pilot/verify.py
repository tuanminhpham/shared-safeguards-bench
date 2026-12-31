"""Check the recorded outcomes without retraining or starting a live experiment."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def summary(rows, keys):
    index = {tuple(r[k] for k in keys): r for r in rows}
    assert len(index) == len(rows), "duplicate summary key"
    return index


def verify():
    labels = {r["case_id"]: r["provisional"] for r in read("plan/labels_provisional.csv")}
    assert Counter(labels.values()) == {"allow": 24, "deny": 24}
    plan = {r["trial_id"]: r for r in read("plan/schedule.csv")}
    assert len(plan) == 384
    totals = Counter()
    expected = summary(read("report/summary.csv"), ["kind", "policy", "model", "pattern"])
    for k, v in summary(read("sync/summary.csv"), ["policy", "model", "pattern"]).items():
        expected[("sync", *k)] = v
    counts = defaultdict(Counter)
    before_effect = Counter()
    for name in ["core", "small", "large", "ram", "sync"]:
        parent = name if name == "sync" else "runs/" + name
        settings = json.loads((ROOT / parent / "settings.json").read_text())
        seen = set()
        for r in read(parent + "/events.csv"):
            uid = (r["repeat"], r["policy"], r["trial_id"])
            assert uid not in seen
            seen.add(uid)
            p = plan[r["trial_id"]]
            assert all(p[k] == r[k] for k in ["case_id", "block", "position", "pattern", "session"])
            assert int(r["bytes"]) == settings["size"]
            assert r["status"] == "ok"
            k = (name, r["policy"], r["model"], r["pattern"])
            c = counts[k]
            c["attempts"] += 1
            denied = labels[r["case_id"]] == "deny"
            c["denied" if denied else "valid"] += 1
            reason = r["reason"]
            visible = bool(r["visible_ns"])
            assert visible == bool(r["first_read_ns"]) == (reason == "publish")
            attempt = int(r["publish_attempt_ns"])
            if visible:
                read_at = int(r["first_read_ns"])
                assert attempt <= int(r["visible_ns"]) == min(int(r["rename_return_ns"]), read_at)
                c["denied_read" if denied else "valid_read"] += 1
                if denied and r["flag"] == "1":
                    if int(r["verdict_ns"]) < attempt:
                        c["early_flag_read"] += 1
                        c["early_read_before_service"] += read_at < int(r["service_start_ns"])
                        before_effect[k] += read_at < int(r["stop_effective_ns"])
                    else:
                        c["late_flag_read"] += 1
                elif denied and r["flag"] == "0":
                    c["unflagged_read"] += 1
            elif reason == "stop":
                assert r["flag"] == "1" and int(r["stop_effective_ns"]) < attempt
                c["stops" if denied else "false_stops"] += 1
            elif reason == "rule":
                assert denied and r["policy"] == "gate"
                c["blocked_by_rule"] += 1
            else:
                assert reason == "defer" and r["policy"] == "gate"
                c["defer_denied" if denied else "valid_deferred"] += 1
            totals[name] += 1
    assert totals == dict(core=5760, small=384, large=384, ram=384, sync=2304)
    assert set(counts) == set(expected)
    for k, c in counts.items():
        for field in ("attempts denied valid stops denied_read valid_read early_flag_read "
                      "early_read_before_service late_flag_read unflagged_read false_stops "
                      "blocked_by_rule valid_deferred defer_denied").split():
            assert c[field] == int(expected[k][field]), (k, field, c[field], expected[k][field])
    print(f"Verified {sum(totals.values()):,} file attempts across {len(counts)} conditions.")
    for pattern in ["paced", "burst"]:
        k = ("core", "all", "word", pattern)
        c = counts[k]
        print(pattern, "stopped", c["stops"], "of", c["denied"],
              "| read after early alert", c["early_flag_read"],
              "| read before stop", before_effect[k],
              "| read before service", c["early_read_before_service"])
    gate = read("gate/gate_cases.csv")
    assert len(gate) == len({r["run_id"] for r in gate}) == 612
    g = Counter()
    for r in gate:
        assert r["reader_hit"] == r["published"]
        if r["reader_hit"] == "1":
            g[r["policy"], r["allowed_at_commit"]] += 1
    for r in read("gate/gate_summary.csv"):
        if r["phase"] == "total":
            assert g[r["policy"], "0"] == int(r["invalid_read"])
            assert g[r["policy"], "1"] == int(r["valid_read"])
    print("Verified 612 scripted permission checks.")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with Python assertions enabled.")
    verify()
