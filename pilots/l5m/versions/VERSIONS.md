# L5M · What survives a documented benchmark update?

This exploratory control compares two unmodified public METR archives. No samples were exchanged, dropped or simulated within an included cell. The question is whether an analyst could substitute one release for another based on equal sample counts. The published transition was deliberate.

## What the records show

The two model-trial pools share 155 exact task IDs overall. Only two alias strings match exactly across releases, GPT-4 0314 and o1-preview. We use no inferred model mapping. These aliases give 305 common (alias, task ID) cells covering 153 tasks. We retain all cells for accounting. Counts differ in 101 cells. Among the 204 equal-count cells, two patterns account for every case.

| Raw run IDs in both releases | Cells | Trials per release | Successes 1.0 → 1.1 | Cells with changed success count |
|---|---:|---:|---:|---:|
| Identical sets | 132 | 1,056 | 1,048 → 1,048 | 0 |
| Disjoint sets | 72 | 550 | 312 → 315 | 34 |

All 1,056 common raw IDs match on every field except two task weights, which both change for every shared record. This supports record continuity while showing why a release-specific weighting rule matters. Task version, scaffold and timestamp metadata are absent for these matching records. Missing versions cannot establish equal definitions.

In the other 72 cells, the recorded model, scaffold and time limit match. The releases have no common task version within any of these cells and no identical nonmissing start or end time within a cell. Human duration matches in 48 cells. The pattern is consistent with different trials on versioned tasks. Metadata alone cannot establish the extent of task changes or prove the provenance of each execution. In particular, **zero common cells have a shared explicit task version**. We cannot test same-version replacement from this contrast.

The small aggregate difference of three successful trials conceals increases in 20 cells and decreases in 14. The sum of absolute cell differences is 77 successes. This is a descriptive measure of variation across cells. No individual outcome flips can be inferred for disjoint IDs. Another 38 cells match in both count and total successes despite distinct run sets. These comparisons use binary successes and do not reproduce METR's time horizon estimates.

## Interpretation and sources

[METR's release announcement and footnote 1](https://metr.org/blog/2026-01-29-time-horizon-1-1/) describe revised tasks, an infrastructure transition and exceptions for GPT-4-32k-0314 and o1-preview on Vivaria. The announcement covered 14 re-estimated models at launch. Our pinned 1.1 snapshot contains 20 aliases. We compare literal archive fields and make no claim that the two matched names exhaust the comparable models.

[Archive 1.0](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-0/data/raw/runs.jsonl) and [archive 1.1](https://github.com/METR/eval-analysis-public/blob/52cb829c7a2efb2d659285c4b1768d191d97f8d2/reports/time-horizon-1-1/data/raw/runs.jsonl) contain distinct, legitimate releases. A frozen roster check should establish whether a report reproduces its declared release. Authorized revisions need their own reference roster, scoring rules and documented mapping. An automatic alarm on every cross-release difference would conflate legitimate updates with errors. This control establishes neither an incident nor a field detection rate. Changes could reflect task revisions, trial variation or other protocol changes. Two aliases cannot establish generality.

## Reproduce

Run from this directory with Python 3.12. The first check uses the small anonymous cell table offline. The second optionally downloads or reuses the original JSONL files with curl via the adjacent metr module, checks source digests, compares both numeric extracts, repeats the original string joins and compares every cell byte for byte.

```sh
out=$(mktemp)
python3 -B versions.py > "$out" && diff -u summary.json "$out"
raw=$(mktemp -d)
python3 -B versions.py --raw "$raw" > "$out" && diff -u summary.json "$out"
```

The procedure excludes the human alias. It uses original run and task identifiers before anonymization. The per-release numeric ranks from the adjacent replay have no cross-release meaning. In cells.csv, alias and task index the sorted labels in the common cells. The suffixes 0 and 1 denote releases 1.0 and 1.1. Each shared field counts distinct matching non-null values. Each same field requires exactly one identical non-null value on both sides. The missing-version flag records any null. All success counts use score_binarized. The offline summary tests internal consistency. Only the raw check verifies the original metadata and identifiers.
