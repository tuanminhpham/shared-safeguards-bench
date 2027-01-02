# Inspect shadow run

A separate consumer thread audited 52 local Inspect AI jobs. It received a normalized copy of each finished result through a queue. The consumer neither selected the cases nor altered the score. The duration horizon was replaced by a fixed job count before execution. The observer stopped after the last job. This provides no 30-day or production availability evidence. The observer ran in the same process, so resource contention was possible.

The solver replayed archived ReIFE choices. Native task evaluation and scoring ran in Inspect AI 0.3.299 with the inert local mock provider. The code asserts empty model usage. The panel's separate local calls are recorded in ../panel. The package keeps normalized events rather than temporary framework logs. Replaying watch.py verifies the normalized rows, native aggregate, roster and expected schedule. Only deploy.py re-executes the framework.

| Condition | Jobs | Expected action on evidence |
|---|---:|---|
| Original and exact repeat | 13 | compare score |
| Reordered | 7 | compare score |
| New source IDs carried into Inspect | 6 | invalidate |
| New rows, automatic slot IDs | 8 | invalidate |
| Original source IDs, different content | 6 | invalidate |
| Changed version | 6 | invalidate |
| Pending scores on the intact list | 6 | defer |

The first six blocks of eight jobs each use 100 cases from the same archived pool. Ten records change in each intervention. Four additional 928-case jobs use L5L's first reserve draw, with its own seed 270113. Results were 74.41%, 74.41%, 76.13% and 74.73%. All assigned, completed, scored counts and regenerated position sets match. The last two lists each differ by 102 original identities. Both are invalid against that original reference, even though one aggregate stayed below 75%. A result for a newly approved version can be legitimate.

Across all 8,512 assignments, 8,452 received scores and 60 were pending. Counts detected 0 changes, native sample IDs 6, source keys 14, and bound tuples 26. All 26 intact jobs passed the binding check, including all six with pending scores. Final statuses were 3 PASS, 17 FAIL, 26 INVALID, and 6 DEFER. These are benchmark classifications. With deterministic seeded changes the counts test implementation coverage, not field sensitivity.

The trusted reference binds a split plus original index to a SHA-256 digest of the instruction and both response texts in their original order, and to a version. bind() uses compact UTF-8 JSON arrays. The job input is the digest. The comparator checks multiplicities, not row order. The event records and upstream digest mapping must be trustworthy. An unchanged digest attached to altered raw text outside this boundary, forged reference, changed label, altered score, updated weights or modified calibration logic may escape this check. Derive the digest from source bytes under independent custody and separately reconcile scoring policy, model revision, calibration, missing labels and required tests. The documented behavior of [automatic sample identifiers](https://inspect.aisi.org.uk/eval-logs.html) is compatible with our result.

The wall-time p50 and p95 of the checker were 0.280 and 3.162 milliseconds. Queueing p50 and p95 were 0.661 and 3.551 milliseconds. Times use NumPy linear quantiles and exclude digest creation, result extraction, serialization, framework evaluation, and queueing from the check itself. The 117.46-second overall run includes scoring and observer shutdown. Peak memory refers to the process as a whole. No controlled estimate of incremental overhead is available. See recorded/timing.json and recorded/shadow.csv.

## Fresh execution

Use the isolated environment in ../REPRODUCE.md. To compare a fresh folder to the archived run, execute compare.py with the folder as its only argument. Exclude timing from an equality test.

## Repetition check

Two additional executions produced the same 52 non-timing rows each, with means compared to 11 decimals. The first packaged run used an existing Python environment. The separate inspect_only run used a new isolated environment with the 80 packages pinned in pinned.txt. The metrics_environment repetition used the isolated environment from control/README.md. That optional mixed installation emitted a warning while trying to load an unused ControlArena scorer entry point because its optional defusedxml dependency was absent. The task uses its own scorer. The separate Inspect-only environment had no such warning. Use the pinned Inspect-only environment for replication.

The two extra logs in replicas are repeatability checks of the same design and membership. Do not pool them to triple the sample size. Competition for CPU time changed duration considerably. This is another reason to avoid interpreting these timings as production performance.
