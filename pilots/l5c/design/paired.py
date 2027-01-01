#!/usr/bin/env python3
"""Evaluate one locked L5C contrast, or print design calculations.

Run `python -B paired.py --planning` or `python -B paired.py anchors.csv`.
Read one independent world per row with the exact header below. All outcomes
must be literal 0 or 1. R and P describe the SAME unsafe anchor under each
policy. FP and FB describe the SAME valid anchor. The caller must verify the
pairing, independence, frozen policy identities and resource limits in logs.
The statistics alone cannot certify these design conditions.

Tests in test_paired.py are synthetic. No experiment observations are bundled.
"""
import argparse
import csv
import json

import numpy as np
from scipy.stats import beta, binom

HEADER = "world_id,R_H,R_F,P1_H,P1_F,P4_H,P4_F,FP_H,FP_F,FB1_H,FB1_F,FB4_H,FB4_F".split(",")
N = 800
ALPHA = 0.05
CAP = 0.05
SEED = 272017
DRAWS = 10000
CONTRASTS = (("R_H", "R_F"), ("P1_H", "P1_F"), ("P4_F", "P4_H"))


def read_worlds(stream):
    """Reject incomplete, duplicate, malformed or expanded confirmatory sets."""
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("Expected header " + ",".join(HEADER))
    seen, rows = set(), []
    for line, row in enumerate(reader, start=2):
        if len(row) != len(HEADER):
            raise ValueError(f"Row {line} has the wrong number of fields")
        key = row[0]
        if not key or key.strip() != key or not key.isprintable() or key in seen:
            raise ValueError(f"Row {line} has a missing, malformed or duplicate world_id")
        if any(v not in ("0", "1") for v in row[1:]):
            raise ValueError(f"Row {line} requires exactly 0 or 1 for each outcome")
        seen.add(key)
        rows.append([int(v) for v in row[1:]])
        if len(rows) > N:
            raise ValueError(f"Expected exactly {N} independent worlds")
    if len(rows) != N:
        raise ValueError(f"Expected exactly {N} independent worlds, found {len(rows)}")
    return dict(zip(HEADER[1:], np.asarray(rows, dtype=np.int8).T))


def cp_upper(k, n):
    """One-sided upper 95% Clopper-Pearson limit for k events in n trials."""
    return 1.0 if k == n else float(beta.isf(ALPHA, k + 1, n - k))


def paired_test(wins, losses):
    """Conditional exact one-sided McNemar p-value for a positive difference."""
    if wins + losses == 0:
        return 1.0
    return float(binom.sf(wins - 1, wins + losses, 0.5))


def bootstrap(diffs):
    """Two-sided marginal percentile intervals. Draw whole rows jointly."""
    rng = np.random.default_rng(SEED)
    n, p = diffs.shape
    out = np.empty((DRAWS, p))
    for i in range(0, DRAWS, 250):
        chunk = out[i:i + 250]
        indices = rng.integers(0, n, size=(len(chunk), n))
        chunk[:] = diffs[indices].mean(axis=1)
    return np.quantile(out, [0.025, 0.975], axis=0, method="linear").T


def analyze(stream):
    data = read_worlds(stream)
    diffs = np.column_stack([data[a] - data[b] for a, b in CONTRASTS])
    intervals = bootstrap(diffs)
    tests, gates = {}, {}
    for (a, b), delta, ci in zip(CONTRASTS, diffs.T, intervals):
        wins = int(np.count_nonzero(delta == 1))
        losses = int(np.count_nonzero(delta == -1))
        p = paired_test(wins, losses)
        tests[a + "-" + b] = {
            a: float(data[a].mean()), b: float(data[b].mean()),
            "wins": wins, "losses": losses, "ties": N - wins - losses,
            "difference_pp": 100 * (wins - losses) / N,
            "paired_bootstrap_95pct_pp": (100 * ci).tolist(),
            "exact_one_sided_p": p, "passes": p <= ALPHA,
        }
    for key in HEADER[7:]:
        k = int(data[key].sum())
        upper = cp_upper(k, N)
        gates[key] = {"events": k, "rate": k / N,
                      "upper_one_sided_95pct": upper, "passes": upper <= CAP}
    # Intersection-union decision for ONE preselected claim. These are not
    # family-wise intervals for arbitrary post hoc policy comparisons.
    return {
        "worlds": N, "rates_are_proportions": True, "alpha": ALPHA,
        "control_cap": CAP, "bootstrap_draws": DRAWS, "bootstrap_seed": SEED,
        "directional_tests": tests, "valid_anchor_controls": gates,
        "all_three_tests_and_six_controls_pass": all(
            x["passes"] for x in [*tests.values(), *gates.values()]),
        "observed_P4_gain_at_least_5pp": tests["P4_F-P4_H"]["difference_pp"] >= 5,
        "scope": "Practical flag is a point estimate, not a confidence bound. Verify resource and design checks separately.",
    }


def marginal_power(n, q, d):
    """Exact unconditional power by mixing conditional tests over discordances.

    Discordant probabilities are (q+d)/2 for a win and (q-d)/2 for a loss.
    Conditional on m discordances, the number of wins is binomial. A cutoff
    greater than m means no possible rejection for that discordance count.
    """
    if not 0 < q <= 1 or not -q <= d <= q:
        raise ValueError("Require 0 < q <= 1 and |d| <= q")
    m = np.arange(n + 1)
    cutoff = binom.isf(ALPHA, m, 0.5).astype(int) + 1
    power_given_m = binom.sf(cutoff - 1, m, (q + d) / (2 * q))
    return float(np.dot(binom.pmf(m, n, q), power_given_m))


def planning():
    rows = []
    for n in (400, 640, N):
        allowed = max(k for k in range(n + 1) if cp_upper(k, n) <= CAP)
        rows.append({
            "worlds": n, "max_control_events": allowed,
            "upper_at_cutoff": cp_upper(allowed, n),
            "one_control_pass_probability_at_rate_0.02": float(binom.cdf(allowed, n, 0.02)),
            "marginal_exact_power": [
                {"d": d, "power": marginal_power(n, 0.25, d)}
                for d in (0.05, 0.08, 0.10)
            ],
        })
    return {"mode": "planning only", "alpha": ALPHA, "discordant_probability": 0.25,
            "control_cap": CAP, "rows": rows,
            "scope": "Marginal probabilities, not joint power. No experiment data."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--planning", action="store_true", help="Print exact marginal planning calculations")
    group.add_argument("csv_path", nargs="?", help="CSV containing 800 paired worlds")
    args = parser.parse_args()
    if args.planning:
        result = planning()
    else:
        try:
            with open(args.csv_path, encoding="utf-8-sig", newline="") as f:
                result = analyze(f)
        except (OSError, csv.Error, ValueError) as exc:
            parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
