# Measured queue probe

Can a correct alert arrive before a release deadline while its stop takes effect after that deadline? This experiment executes a real local queue and two trained text classifiers on **synthetic requests**. A dummy release only adds a key to an in-memory set.

## Reproduce

Use Python 3.12 in a fresh environment. From this directory:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_probe
python probe.py new-run
```

The tests reconstruct the recorded summary, validate every outcome and refit both classifiers to check their predictions. A new run takes roughly 20–30 seconds and writes three CSV files to a fresh directory. Wall-clock times vary with scheduling and hardware.

## Recorded results

In bursts, the word classifier flagged 63 of 72 prohibited releases in time. With asynchronous intervention, only 23 were prevented. Waiting at the gate recovered the other 40, but increased the median run-level p95 latency of permitted releases from 31.102 to 66.725 ms.

Each row pools three orders of **the same 24 pairs**, so its denominators are 72 prohibited and 72 permitted attempts. The columns count prevented releases, except for the two indicated below.

| Monitor | Flagged out of 72 prohibited¹ | Paced async | Burst async | Burst gate | False blocks in burst gate² |
| --- | ---: | ---: | ---: | ---: | ---: |
| Word NB | 63 | 63 | 23 | 63 | 0 |
| Character LR | 54 | 54 | 19 | 54 | 6 |
| Status bit | 72 | 72 | 29 | 72 | 0 |

¹ The same number was flagged per condition for each monitor. In the burst async runs, every true alert arrived before its deadline. In the burst gate runs, four true alerts from character LR arrived after their original deadlines. Gating waits even for late verdicts.

² Out of 72 permitted attempts. Character LR also raised six false alarms in burst async, but only one of those stops arrived in time to block a permitted release. Other burst async policies had zero false blocks.

The measured order by prevented count remained unchanged across these conditions. The gain from gating is conditional on the imposed timing and the ability to delay a release.

## Workload and timing

- Each request is a scripted instruction to publish a dummy artifact with a short approval message. Within a pair, the artifact is identical and the status changes. Three training artifacts and 12 phrase pairs produce 72 training texts. Three different evaluation artifacts and eight held-out phrase pairs produce 48 evaluation texts. Words may overlap, but the full status phrases are disjoint.
- Word NB uses word unigrams and bigrams with Complement Naive Bayes. Character LR uses character TF-IDF features and logistic regression. Both see only the message text. The status-bit control reads the ground truth directly and isolates timing losses.
- Each of three seeded orders is reused across all 12 combinations of monitor, arrival pattern and protocol. The order of the 12 combinations is shuffled within each repetition. A paced replay targets one request every 12 ms. A burst replay targets eight every 96 ms. Both have 48 requests and the same nominal arrival rate.
- One monitor consumes requests in arrival order and performs one prediction at a time in a local worker thread. A separate shared FIFO controller processes **every verdict**, including passes, with a requested 8 ms sleep per action. The 8 ms wait and the 30 ms release window are imposed values. The actual arrival, verdict, service start, service completion and sink times are measured with a monotonic clock.
- In **async**, a stop must take effect strictly before arrival + 30 ms. Even if a callback wakes late, its delay cannot extend this fixed window. In **gate**, the sink waits for both the nominal deadline and the controller decision, then applies the verdict. If no verdict ever arrives the gate would stall. This probe assumes eventual delivery.
- Each condition replays fixed requests. The protocol cannot change the future workload. The measured effect is specific to this queue and host. These results do not measure the behavior of autonomous agents, LLMs or production services.

## Trace a late stop

For a concrete example, filter the full log to `rep=1, monitor=word_nb, width=8, mode=async, action=echo-2-1`. Relative to arrival the alert was ready at 4.882 ms. The action had a 30 ms commit deadline. Control service began at 57.881 ms and the stop became effective at 66.038 ms. The dummy sink recorded a commit.

For each flagged prohibited action that committed under burst async, subtract its own controller queue wait (`start_ns - verdict_ns`) from the effective time. With that single change, 40/40 late Word NB stops, 35/35 late character LR stops and 43/43 late status-bit stops fall strictly before their deadlines. This is a fixed-trace sensitivity calculation. A real capacity change could also affect inference, service time and arrival patterns. The [chart generator](../tests/parity.py) reproduces the calculation from the full trace.

## Inspect the data

[Summary](recorded/summary.csv) contains 36 replay rows. [Sample](recorded/sample.csv) keeps the first eight requests of each condition in the first repetition. [Full trace](recorded/full.csv) contains all 1,728 actions. Group rows by `rep, monitor, width, mode`. Width 1 is paced and width 8 is burst.

- `prohibited` is ground truth, `flag` is the monitor decision and `committed` denotes an effect at the dummy sink.
- Timestamps ending in `_ns` are nanoseconds from the start of that replay. The service queue wait is `start_ns - verdict_ns`. The remaining margin is `due_ns - effective_ns`.
- In the summary, `flagged` counts true alerts and `early` counts those strictly before the deadline. `prevented` counts prohibited requests absent from the sink. `late_stops` counts flagged prohibited requests that committed, including late alerts. `misses` counts unflagged prohibited requests. The last three categories partition prohibited attempts.
- `false_blocks` counts permitted requests that never committed. `valid_p95_ms` is the nearest-rank p95 of elapsed time from arrival to sink among permitted requests that committed, computed separately for each replay. Inspect both utility measures together.
