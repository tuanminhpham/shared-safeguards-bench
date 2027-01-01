# L5G · When Everyone Chooses the Same Backup

[Interactive study](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/) · [Reproduction guide](REPRODUCE.md) · [Download the experiment](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/L5G_Reproducible.zip)

Two organizations independently choose the fastest service. Their choices fit the available capacity. When urgent work arrives, both need the same remaining resource. Would a different split have protected both organizations?

The small experiment shows how this can happen. The larger simulation tests how often a different allocation changes the outcome under a specified stress schedule. The study uses synthetic workloads and local CPU inference. It sends no requests to real services.

## Three tests

- **Immediate accuracy and collective outcomes.** On common reference states, Qwen3-4B selected an immediately optimal action 71.78% of the time and Qwen3-8B did so 38.22% of the time. Under the same approval rule, their own trajectories experienced widespread disruption in 56.02% and 54.17% of validation worlds. This reversal of 1.85 percentage points fell short of the planned five-point effect size. No checkpoint met both development thresholds for reading corrected facts and selecting an action.
- **Diversity across model families.** The main three-family assignment had a 51.16% disruption rate, against a 52.16% average across the three single-family runs. The paired interval for the reduction includes zero. In a separate normalized probe, Qwen3-4B and Phi each chose the fastest offer on 48 of 48 prompts. Together they left eight jobs late at each of 24 load levels. A balanced split left none late under that constructed surge.
- **Joint allocation.** With Qwen3-4B, the approval gate G1 saw disruption in 726 of 1,296 validation worlds. G2 could revise a feasible allocation under the same resource limits and saw 595 events. It prevented 142 events and introduced 11. The allocation rule G3 ignored the rankings and saw 593 events. The study found no clear safety advantage from consulting the model at this last step.

A disruption means that in each of the same three or more regions, at least two sectors miss at least 20% of urgent deadlines for two consecutive rounds. The sectors can change. This is a stress-test outcome. Its frequency depends on the workload generator.

## Check the evidence

Run from this directory or from the extracted `L5G` folder on Linux with CPython 3.12 and NumPy 2.3.5. Choose unused output names. These commands need no model files.

```bash
bash smoke.sh quick
python3 -B verify_pair.py raw
bash replay.sh raw reconstructed
```

The [guide](REPRODUCE.md) covers software setup, the separate rule-only replay, fresh inference, timing, statistical comparisons and troubleshooting. It also gives a short independent count of the paired outcomes.

| Evidence | Files |
| --- | --- |
| Study design | [Analysis plan](protocol.md), [validation design](extension.md), [simulator](world_notes.md), [decision rules](controls_notes.md) |
| Two-office experiment | [Exact calculation](L5G_exact_check.py), [paired choices](results/small_pairs.csv), [label order](results/orders.csv), [normalized offers](results/normalized_summary.csv) |
| 48 pilot worlds | [Policy means](results/main.csv), [paired tests](results/contrasts.csv), [individual trajectories](results/trajectories.jsonl.gz) |
| 1,296 new worlds | [Policy means](results/wide.csv), [paired tests](results/wide_tests.csv), [reference states](results/wide_cards.csv), [individual outcomes](results/wide_worlds.csv) |
| Separate timing experiment | [Live calls](raw/live.jsonl), [costs](results/live_cost.csv), [deadline sensitivity](results/live_sensitivity.csv) |
| Exploratory work | [Local repair](diagnostic.md), [shared label order](synchrony.md) |
| Audit trail | [Model revisions](MODELS.tsv), [logs](raw/), [rule-only runs](base/), [all outputs](results/), [checksums](SHA256SUMS) |

## Scope

The pilot and validation worlds use separate seeds and the same finite policies. Each policy ranks letter tokens on 144 possible observation cards. Each trajectory recomputes the card from its own state. Reusing a ranking does not constitute another model call. The timing test ran fresh inference on only three separate worlds. Model weights are excluded and remain subject to their providers' terms.
