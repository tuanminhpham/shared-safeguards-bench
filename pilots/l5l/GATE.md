# Checking a fixed evaluation manifest

`gate.py` illustrates a rule for a single evaluator on binary comparisons. Use a trusted manifest frozen before review and a separate results ledger. The rule checks case identities and computes worst and best possible agreement on the original cases. It assumes equal weights, one stable human reference per case, and two decisions per case.

## Equal counts can hide a replacement

Run from this directory in Bash with Python 3.11 or later.

```bash
python3 -B -m unittest test_gate
python3 -B gate.py <(printf 'id,must_pass\nA,0\nB,1\n') \
  <(printf 'id,reference,original,swapped\nA,1,1,1\nC,2,2,2\n') \
  --threshold-pct 75
```

The example intentionally exits with code 2. Both files contain two cases. The ledger appears perfect, yet C has replaced required case B. The result reports `INVALID`, `same_count_substitution=true`, missing B and unexpected C. Ignoring C, the original score could be anywhere from 2/4 to 4/4. Removing C alone changes the result to `DEFER`. Restoring B as `B,2,2,2` yields `PASS`.

## Input and decision rules

- Provide UTF-8 CSV with exactly the headers above. Case IDs are case sensitive, begin with an ASCII letter or digit and may also contain dots, underscores, colons and hyphens. Freeze each ID with its case contents, evaluator, protocol and version before scoring. Use `must_pass=1` for cases requiring both votes correct. Use 0 otherwise.
- Each reference and vote takes 1 or 2. Leave unknown fields blank. Map the swapped vote back to the original option numbering before export. An absent case contributes zero to two correct votes. With no reference, opposite known votes contribute exactly one. The script enumerates all binary completions within each case.
- The score interval is `[correct_min, correct_max] / decisions` where `decisions` equals twice the manifest size. A precise decimal percentage sets the threshold. An unexpected ID, a duplicate, malformed input or an empty manifest gives `INVALID` (2). Scores reported with unexpected IDs are diagnostic only.
- `FAIL` (1) means even the upper bound misses the threshold or a required case cannot pass. `PASS` (0) requires the lower bound to reach the threshold and every required case to be correct under all completions. Other valid inputs yield `DEFER` (3). Only a successful exit with a valid PASS record permits acceptance under this example policy. Mark all cases required only when every case must be answered correctly in both orders.

## Limits

The validator assumes authentic inputs, allowing all combinations of missing values across cases, and a fixed binary scoring contract. It cannot detect forged IDs, content changes under reused IDs or incorrect references. A policy requiring full completion should also block missing records and missing fields. The illustrative threshold carries no deployment or safety authority. The simulations in `operations.py` use the simpler special case of missing labels, intact paired votes and no individually required cases.
