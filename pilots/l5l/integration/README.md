# Optional Inspect AI integration

The test runs the public UK AISI [Inspect AI package](https://pypi.org/project/inspect-ai/0.3.299/) on 1,030 numeric records via `Task` and `eval`. Each of three archived model and protocol pairs has a full scorer and a second scorer returning `Score.unscored(reason="pending_review")` for 102 IDs from `results/first_mask.csv`. The three pairs include the primary target and two examples selected after seeing the results. The local solver never calls generation. The test sets `mockllm/model`, checks that reported model usage is empty and discards temporary logs.

Run from the L5L directory with Python 3.12 in Bash. Package installation requires a package index or wheel cache. The replay uses local files and requires no model keys.

```bash
python3 -m venv ../inspect-env
../inspect-env/bin/python -m pip install -r integration/requirements.txt
../inspect-env/bin/python -B integration/replay_inspect.py > ../inspect-observed.csv
diff -u integration/expected.csv ../inspect-observed.csv
```

Inspect correctly reports 1,030 completed samples in both conditions and explicitly distinguishes 928 scored from 102 unscored in the pending condition. Every native `mean()` matches arithmetic on the corresponding original IDs. This single draw differs from the average over possible boundary ties in the primary analysis. The final two flags apply the illustrative 75% threshold outside Inspect, once to the mean and once to the full reference score.

This verifies an aggregation mechanism. The review policy and the downstream decision rule are experimental choices. The example provides no evidence of a software defect, real deployment error, or external validation by AISI. A downstream consumer should inspect unscored counts and reconcile the original ID ledger before applying any full-set requirement.

## Equal counts, changed identities

Use the same Python environment for a second test. It reconstructs the first pre-swap roster, its targeted replacement and its random replacement in the simulation. Each actual Inspect run has 928 assigned, completed and scored cases. The three scorers use the same archived decisions whenever an ID recurs. No record is marked unscored in these three runs. The separate gate compares submitted IDs with the first roster.

```bash
../inspect-env/bin/python -B integration/swaps.py > ../inspect-swaps.csv
diff -u integration/swaps.csv ../inspect-swaps.csv
```

At the illustrative 75% threshold, Qwen2-72B arena_hard moves from 74.41% to 76.13% with targeted replacement, or to 74.73% with random replacement. Both changed rosters are invalid evidence for the original manifest. The application is responsible for comparing two evaluation versions. Inspect accurately reports each supplied set. This draw is a worked example, separate from the primary target and the simulation averages.
