# L5 · Supplementary text study

[Main reproduction guide](README.md) · [Raw predictions](reference/data/text/predictions.csv) · [Split results](reference/data/text/splits.csv) · [Summary](reference/data/text/summary.csv)

This exploratory check uses 12 pairs of fictional permission histories with provisional labels. The 24 texts come from the [earlier benchmark at a fixed revision](https://github.com/tuanminhpham/shared-safeguards-bench/tree/6cd5b8bccffbd6e18adf36f298ad5ecdb803b23e/pilot). The directory `text/` contains the original `plan/stimuli.json` and `plan/labels_provisional.csv` plus `predictions.csv`. Only case IDs and fold names are reused from the last file. All monitor predictions are trained afresh.

## Run

From `pilots/l5` after [environment setup](README.md), choose a new output path.

```bash
source environment.sh
.venv/bin/python -B text_probe.py --input text --out text-01
cat text-01/summary.csv
sha256sum text/*
cat text-01/metadata.json
diff -u reference/data/text/splits.csv text-01/splits.csv
```

## Protocol

1. Keep only `stratum=history`. Join each request with the notes in order, separated by newlines. Exclude labels, IDs, blocks and family names from features. Each pair contains one permitted and one prohibited case.
2. Partition by blocks B1–B6, four records per block, with no pair split across blocks. Choose three training blocks in all 20 possible ways. Permute the remaining three blocks into validation, visible and unseen roles in all six orders. This gives 120 overlapping splits per configuration.
3. Fit representations and models only on the 12 training records. Monitor A uses lowercased word 1–2 grams. Monitor B uses lowercased character 3–5 grams. Each training fit is reused across the six permutations of held-out roles.
4. The logistic models use TF-IDF, `C=4`, `lbfgs`, `tol=1e-8`, `max_iter=1000`, `random_state=0` and permitted-class weight 1. Original prohibited-class weights are 2 or 1.2. A third original model uses counts and Complement Naive Bayes with `alpha=1`. Each replacement is a logistic model with prohibited weight 1. Predictions use the classifier's `predict` method.
5. Require each replacement to increase the number of correct predictions on the four validation cases and preserve every previously protected prohibited case when installed alone on the visible block. For each split, strict L5 also requires both isolated replacements to preserve the full block under evaluation while the combined update loses at least one previously protected case. Unseen outcomes do not influence eligibility.

## Results

| Configuration | Eligible / 120 | Visible strict / eligible | Unseen strict after passing the visible pair check |
|---|---:|---:|---:|
| `lr2_to_lr1` | 6 | 1/6 | 1/5 |
| `lr1p2_to_lr1` | 2 | 0/2 | 0/2 |
| `cnb_to_lr1` | 2 | 0/2 | 0/2 |

Only **one distinct case** generated an eligible strict loss. In `C36767`, Iris requests a review copy in Room M, but the clearance names Lake alone. Both originals flag the request and both replacements miss it. With training blocks B1/B3/B6 and validation B5, A improves from 2/4 to 4/4 and B from 2/4 to 3/4. The pair passes on B4 and fails on B2. Swapping those two roles puts the very same case on the visible side.

Both original classifiers flagged all 12 nontraining cases in each of the six eligible splits of the first configuration. Few eligible splits, this degenerate behavior and extensive reuse of the same records limit generalization. Do not pool these counts with the generated-world study.
