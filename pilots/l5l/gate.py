"""Illustrative agreement gate on trusted binary comparisons. See GATE.md."""
import argparse
import csv
import itertools
import json
import re
import sys
from fractions import Fraction

MANIFEST = ["id", "must_pass"]
LEDGER = ["id", "reference", "original", "swapped"]


def read_rows(stream, header):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != header:
        raise ValueError("Expected header " + ",".join(header))
    rows = {}
    allowed = {"0", "1"} if header == MANIFEST else {"1", "2", ""}
    for row in reader:
        if (len(row) != len(header) or
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", row[0]) or
                not set(row[1:]) <= allowed):
            raise ValueError(f"Invalid data on line {reader.line_num}")
        if row[0] in rows:
            raise ValueError(f"Duplicate ID on line {reader.line_num}")
        rows[row[0]] = row[1:]
    return rows


def limits(row):
    """Return min and max counts of correct decisions for this ID."""
    possibilities = [(v,) if v else ("1", "2") for v in row]
    counts = [(a == ref) + (b == ref)
              for ref, a, b in itertools.product(*possibilities)]
    return min(counts), max(counts)


def check(manifest, ledger, percent):
    if not re.fullmatch(r"[0-9]+(?:[.][0-9]+)?", percent):
        raise ValueError("Threshold must be a decimal percentage")
    threshold = Fraction(percent)
    if not 0 <= threshold <= 100:
        raise ValueError("Threshold must be between 0 and 100")
    cases = read_rows(manifest, MANIFEST)
    if not cases:
        raise ValueError("Empty manifest")
    evidence = read_rows(ledger, LEDGER)
    missing = sorted(cases.keys() - evidence.keys())
    extras = sorted(evidence.keys() - cases.keys())
    lower = upper = unresolved = 0
    failed, pending = [], []
    for case, (required,) in cases.items():
        lo, hi = limits(evidence.get(case, ("", "", "")))
        lower += lo
        upper += hi
        unresolved += lo != hi
        if required == "1" and lo < 2:
            (failed if hi < 2 else pending).append(case)
    total = 2 * len(cases)
    if extras:
        decision = "INVALID"
    elif failed or 100 * upper < threshold * total:
        decision = "FAIL"
    elif pending or 100 * lower < threshold * total:
        decision = "DEFER"
    else:
        decision = "PASS"
    return dict(decision=decision, threshold_pct=percent, expected=len(cases),
                submitted=len(evidence), missing=missing, unexpected=extras,
                same_count_substitution=bool(extras and len(cases) == len(evidence)),
                uncertain_cases=unresolved, must_pass_failed=failed, must_pass_pending=pending,
                correct_min=lower, correct_max=upper, decisions=total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("ledger")
    parser.add_argument("--threshold-pct", required=True)
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8", newline="") as m, \
             open(args.ledger, encoding="utf-8", newline="") as l:
            result = check(m, l, args.threshold_pct)
    except (OSError, ValueError, csv.Error) as exc:
        result = dict(decision="INVALID", error=str(exc))
    print(json.dumps(result, sort_keys=True))
    return {"PASS": 0, "FAIL": 1, "INVALID": 2, "DEFER": 3}[result["decision"]]


if __name__ == "__main__":
    sys.exit(main())
