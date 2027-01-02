# FaithBench transfer check

## Attribution and reuse

We adapted numerical data from Forrest Sheng Bao and colleagues, [FaithBench, NAACL 2025](https://aclanthology.org/2025.naacl-short.38/), using the [Vectara release](https://github.com/vectara/FaithBench/tree/cf89797d82812c23b5d5e5c121f1d9b8983bbbce). The original [license](https://github.com/vectara/FaithBench/blob/cf89797d82812c23b5d5e5c121f1d9b8983bbbce/LICENSE) is [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The adapted numerical extract and derived FaithBench results are shared on the same terms. Preserve attribution, identify changes, use noncommercially and license adaptations under the same terms. No endorsement is implied.

We removed text and annotator information, assigned passage numbers, pooled span labels, converted scores to binary decisions and simulated omission. No new model calls were made.

## Run and verify

From L5L with NumPy 2.3.5, run the first command for offline analysis. The optional second command verifies all 15 original JSON files against faith.sha256, reconstructs data/faith.csv in memory and checks byte equality before scoring.

```sh
python3 -B faith.py OUT
python3 -B faith.py OUT /path/to/data_for_release
```

Obtain the second command's inputs from [the pinned release folder](https://github.com/vectara/FaithBench/tree/cf89797d82812c23b5d5e5c121f1d9b8983bbbce/data_for_release). Batches 1–12 and 14–16 contain 750 summaries from 75 passages, each summarized by ten models. The top-level CSV also includes 50 excluded cases. Use the JSON batches. The sample key combines batch and sample_id. source_group numbers distinct source passages by first occurrence in manifest order.

## Labels and predictions

The worst column gives the most severe recorded label. No label means Consistent (0). The other values are Benign (1), Questionable (2) and Unwanted (3), including its intrinsic and extrinsic subtypes. Counts are 175, 64, 72 and 439. For the binary test, consistent includes Benign (239) and inconsistent includes Questionable (511). This follows the positive and negative grouping in Table 2. Two subtype-only cases move between Questionable and Unwanted if only exact top-level labels are used. Their binary labels stay the same.

We use the archived metadata fields. A detector vote of 1 means the summary passes. A vote of 0 flags a problem. HHEM fields use 1 at scores of 0.5 or above, following the [authors' evaluation code](https://github.com/forrestbao/faithbench/blob/0497b6db9c3c52bc9aabb0cd046e8ac815edbd13/eval/utils.py#L390-L421). No threshold was fitted here. The primary detector in this extension is hhem-2.1. The other targets are hhemv1, hhem-2.1-english, trueteacher and true_nli. Two missing True-NLI predictions in batch 14, IDs 48 and 49, remain blank. True-NLI scores use 748 available rows, 510 inconsistent and 238 consistent. The common selection rule still uses all 750 rows.

## Read faith_results.csv

Three related systems, gpt-3.5-turbo, gpt-4-turbo and gpt_4o, disagree on 254 rows. Withhold 75 rows among the disagreements, giving each split a weight of 75/254 for omission and each unanimous vote a weight of zero. Random omission gives every row a weight of 0.10. Neither rule reads target predictions or human labels.

The 15 result rows cover each target overall and within each class. A success is a correct decision, catching an inconsistent summary or accepting a consistent one as appropriate. The displayed percentage divides expected successes remaining by expected scorable cases remaining. With class-specific denominators, this ratio of expectations can differ from averaging ratios across realized selections. The completed percentage divides those successes by the original scorable count, leaving withheld cases pending. The random comparators use the same two denominators under uniform omission. Deltas subtract the corresponding random comparator in percentage points. Fractional counts represent tie weights.

Intervals use the 2.5th and 97.5th percentiles of 10,000 paired cluster bootstrap draws, NumPy default_rng seed 270112. Resample 75 passages with replacement, keep all ten summaries together and recompute selection weights per draw. These exploratory intervals have no multiplicity adjustment.

## Interpretation

The primary detector's displayed agreement changes from 40.13% under random omission to 39.69% after omitting disputes. All five overall differences have intervals spanning zero. The study deliberately oversampled challenging passages using detector disagreements, including some of the same systems. This is a transfer check on a selected benchmark. It cannot establish a field error rate, a general direction of bias, or the reliability of a release decision.
