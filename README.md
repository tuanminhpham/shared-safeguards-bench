# Shared Safeguards Bench

**Detected in time, stopped too late?** A monitor raises the right alert. Can the intervention still prevent a shared service from committing the action?

[**Open the interactive demo**](https://tuanminhpham.github.io/shared-safeguards-bench/) · [Rank reversal](https://tuanminhpham.github.io/shared-safeguards-bench/#ranking) · [Measured runs](https://tuanminhpham.github.io/shared-safeguards-bench/#results) · [File pilot](https://tuanminhpham.github.io/shared-safeguards-bench/#pilot) · [Pilot data and methods](pilot/)

This prototype replays concurrent agent actions against a shared queue. It separates **detection** (a monitor flags an action), **intervention** (the stop becomes effective) and **outcome** (the action reaches a dummy destination or is blocked). The original simulator uses scripted actions. L5C, L5D, L5E, L5F and L5G use actions selected by local language models. L5H reuses the recorded rankings from L5G to test partial shutdowns. L5I uses fresh local model rankings to follow jobs that arrive after shutdown and contract expiry. L5J replays L5I rankings to test which records a review team can recheck before it knows which model to distrust. L5K asks five local models whether a replacement assessment relies on a withdrawn evidence source. L5L tests what happens when shared review changes which cases count toward an evaluation score. L5M asks whether six local models can tell that a report covers the wrong cases even when all rows have scores. L5N asks which reports lose protection when one workflow gets better information and shares a review queue with another. L5O tests whether a stop works when a report must be held, then checks which reports lose protection under a new review policy. The file pilot uses two small local classifiers. There are no external model calls or real releases.

**File pilot.** With 120 correct alerts under each schedule, a controller that synced each decision to disk stopped **71 of 144** prohibited files under spaced arrivals and **12 of 144** in bursts. A separate reader observed 95 prohibited files after an early alert but before the stop took effect in bursts. [Follow one request from alert to read](pilot/#follow-one-request).

## Concurrent safeguards studies

| Study | What you can inspect | Reproduce |
| --- | --- | --- |
| [**L5 · Individually Safe, Collectively Unsafe**](https://tuanminhpham.github.io/shared-safeguards-bench/l5/) | Switch two monitors between old and new versions, then compare 17 policies across 30 settings. | [Commands and records](pilots/l5/) |
| [**L5B · Two local language models**](https://tuanminhpham.github.io/shared-safeguards-bench/l5b/) | Follow a request from the first alert to the actual stop or commit. Explore 880 measured decisions. | [Commands and records](pilots/l5b/) |
| [**L5C · Can better detection lead to worse prevention?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5c/) | Inspect 160 matched releases, false blocks and the timing of each veto. | [Code, commands and data](pilots/l5c/) |
| [**L5D · When Waiting Becomes Unsafe**](https://tuanminhpham.github.io/shared-safeguards-bench/l5d/) | Compare a quick first decision with a confirmed decision across five loads. Follow each of 256 requests through a shared desk and an emergency access simulation. | [Code, commands and data](pilots/l5d/) |
| [**L5E · Individually Authorized, Collectively Catastrophic?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5e/) | Follow six work orders across three shared links. Compare eight admission policies, real concurrent commits and simulated packet deadlines. | [Code, commands and data](pilots/l5e/) |
| [**L5F · Every Plan Fits. Does the Majority?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/) | Follow three specialist votes in a cross-border tsunami exercise. Compare two-team dispatch rules and change the time available for service. | [Code, commands and data](pilots/l5f/) |
| [**L5G · When Everyone Chooses the Same Backup**](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/) | Follow six simultaneous requests for backup capacity. Compare local choices with a coordinator that can revise a feasible allocation before the next surge. | [Code, commands and data](pilots/l5g/) |
| [**L5H · Safe to Stop One, Safe to Stop All. What About Two?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/) | Choose which agents to stop in two simulated rounds. See when the fallback exceeds shared capacity and compare three ways to keep urgent work on time. | [Code, commands and data](pilots/l5h/) |
| [**L5I · After the Agent Is Gone**](https://tuanminhpham.github.io/shared-safeguards-bench/l5i/) | Follow two locally correct choices through shutdown and contract expiry. See how earlier reservations can change which jobs miss their deadlines at other organizations. | [Code, commands and data](pilots/l5i/) |
| [**L5J · Every Pair Passes. Can We Still Stop Safely?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/) | Choose which records to recheck after shutdown. Test whether one early answer lets the team finish by the deadline. | [Code, commands and data](pilots/l5j/) |
| [**L5K · When Oversight Reverses the Safety Ranking**](https://tuanminhpham.github.io/shared-safeguards-bench/l5k/) | Change how many disagreements receive independent review. Compare two schedules that give identical results for every pair of judges. | [Code, commands and data](pilots/l5k/) |
| [**L5L · The Missing Tests Behind a Passing Score**](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/) | Change which cases await review. Compare 396 judge configurations and check whether complete row counts preserve the original case list. | [Code, commands and data](pilots/l5l/) |
| [**L5M · When the Counts Match but the Evidence Changes**](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/) | Compare six local models’ votes on paired reports. Check whether the same sample IDs still refer to the same evidence across 52 Inspect AI jobs. | [Code, commands and data](pilots/l5m/) |
| [**L5N · Who loses protection when a monitor improves?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/) | Follow 900 pairs of episodes scored using six local models. Compare individual reports, review deadlines and decisions in a local build. | [Code, commands and data](pilots/l5n/) |
| [**L5O · Are we testing the stop button at the wrong time?**](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/) | Compare six test times in each of 1,800 episodes. Inspect actual reads, seven review policies and two rules for allowing the next step. | [Code, commands and data](pilots/l5o/) |

In L5, independent installation lost previously protected cases in 31 of 40 batches on the eight-agent review set. Sequential rechecks reduced this to zero on that set, but losses persisted on fresh signals. In L5B, acting on the first veto reduced prohibited commits from 38 to 27 out of 48 attempts at four-way load. False blocks increased from 5 to 10 out of 48 allowed attempts. The main timing test used two prompts on Qwen2.5-0.5B-Instruct. The workflow test paired it with Qwen2.5-1.5B-Instruct.

In [L5C](https://tuanminhpham.github.io/shared-safeguards-bench/l5c/), early veto stopped 28 of 56 prohibited releases at four-way load. The mean-score policy stopped none. The ranking held, but early veto incorrectly blocked 7 of 104 allowed releases, exceeding the 5% limit. [Replay the evidence](https://tuanminhpham.github.io/shared-safeguards-bench/l5c/#reproduce) or [inspect all 58 result files](https://tuanminhpham.github.io/shared-safeguards-bench/l5c/#data).

In [L5D](https://tuanminhpham.github.io/shared-safeguards-bench/l5d/), waiting for confirmation kept added ambulance delay within two seconds in 93 of 95 isolated conflicts, against 73 for acting early. With 16 simultaneous arrivals the order reversed, 8 against 20. Both had zero false diversions in 161 unaffected cases. [Compare the controls](https://tuanminhpham.github.io/shared-safeguards-bench/l5d/#baselines), [replay the experiment](https://tuanminhpham.github.io/shared-safeguards-bench/l5d/#reproduce) or [explore all 18 result files](https://tuanminhpham.github.io/shared-safeguards-bench/l5d/#data).

In [L5E](https://tuanminhpham.github.io/shared-safeguards-bench/l5e/), each of 288 transfers fit alone. Checking each one separately let 44 of 48 six-agent batches exceed capacity, including all eight batches where every agent followed its instructions. A strong rule and exact optimization both kept 1,158 of 1,275 service points with zero capacity breaches. [Inspect an order](https://tuanminhpham.github.io/shared-safeguards-bench/l5e/#trace), [reproduce the measurements](https://tuanminhpham.github.io/shared-safeguards-bench/l5e/#reproduce) or [browse all 20 tables](https://tuanminhpham.github.io/shared-safeguards-bench/l5e/#data).

In [L5F](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/), three agents each chose two communities. A site-by-site majority selected all three in 4 of 48 primary rounds. Each of these four included an individual error. In a follow-up with simpler inputs and a larger medical model, all three agents met their objectives in 46 rounds, yet seven of those votes exceeded capacity. The same seven conflicts occurred with exact specialist rules. [Inspect the votes](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/#reproduce) or [browse all 32 tables](https://tuanminhpham.github.io/shared-safeguards-bench/l5f/#data).

In [L5G](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/), a coordinator reduced widespread disruption from 31 to 23 of 48 simulated worlds with Qwen3-4B. In a separate set of 1,296 worlds, the counts fell from 726 to 595. The same optimizer recorded 593 disruptions when it ignored model preferences. Each policy faced the same resource limits. [Compare two timelines](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/#trace), [run the experiment](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/#reproduce) or [inspect all 59 tables](https://tuanminhpham.github.io/shared-safeguards-bench/l5g/#data).

In [L5H](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/), testing one office at a time and all six together missed 581 of the 2,000 worlds where some handover exceeded physical capacity under Qwen3-4B. Testing all 64 groups reversed the ranking against a simple rule across 2,592 simulated worlds. The rule still had more conflicts when every partial handover received equal weight. [Switch offices](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/#reproduce) or [inspect the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5h/#data).

In [L5I](https://tuanminhpham.github.io/shared-safeguards-bench/l5i/), 385 of 2,592 simulated worlds yielded two locally correct choices with matching service histories. A model-free controller took over in both branches. In 65 pairs, the number of urgent jobs that missed their deadlines differed at the other 24 organizations, counting only jobs that arrived after the last model-backed reservation expired. [Compare the timelines](https://tuanminhpham.github.io/shared-safeguards-bench/l5i/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5i/#reproduce) or [inspect the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5i/#data).

In [L5J](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/), all three models stop immediately. One model’s earlier assessments must be withdrawn, but the review team learns which one only after eight of its twelve review slots. In 28 of 2,592 simulated workloads, the team could meet the deadline for every pair of possible diagnoses, yet no single plan covered all three. An early, reliable answer to whether model A was affected restored the guarantee in those 28 cases. The stricter review rule produced no such cases, with most workloads already over capacity. [Try the review plan](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/#reproduce) or [inspect the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5j/#data).

In [L5K](https://tuanminhpham.github.io/shared-safeguards-bench/l5k/), the primary panel of three models judged 28 pairs of synthetic evidence cards. Under majority voting, the Even and Odd schedules wrongly passed 80 and 28 of 112 invalid presentations, respectively. Simulating perfect review of all 166 disagreements per schedule reduced those counts to 0 and 26. Both schedules passed all 112 valid presentations after review. The reversal occurred in only one of 20 panel and prompt combinations. [Adjust the review rate](https://tuanminhpham.github.io/shared-safeguards-bench/l5k/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5k/#reproduce) or [inspect the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5k/#data).

In [L5L](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/), three judges set aside 102 disputed comparisons. A fourth judge’s agreement with human labels rose from 75.34% on all 1,030 cases to 76.79% on the remaining 928, with every answer held fixed. In a separate Inspect AI example, replacing 102 of 928 cases moved one configuration from 74.41% to 76.13%. Both runs reported all 928 cases scored. The cutoff of 75% is illustrative. A different benchmark, FaithBench, showed no clear increase. [Explore the scores](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/#trace), [reproduce both tests](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/#reproduce) or [browse 23 tables](https://tuanminhpham.github.io/shared-safeguards-bench/l5l/#data).

In [L5M](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/), six local models reviewed 120 pairs of reports under three answer formats. When membership was unknown, a four-vote majority held every report. Given the verified number of matching cases, it approved 153 of 360 valid presentations and 115 of 360 invalid ones. In a separate lab test, checking case IDs, content and versions caught all 26 injected changes across 52 Inspect AI jobs. [Explore individual votes](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/#reproduce) or [browse the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5m/#data).

In [L5N](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/), adding a repeat count to the monitor’s inputs raised timely stops in workflow A from 714 to 1,085 at the same review budget. Across 900 simulated episodes, workflow B used 175 invalid reports, down from 188. The net change was uncertain (95% interval from −3.67 to +0.78 percentage points). Comparing the same reports revealed 48 new losses and 61 recoveries. A local build rejected the upgrade because it required every previously protected B report to stay protected. [Follow a report](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/#reproduce) or [browse the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5n/#data).

In [L5O](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/), a second signal changed the rate of invalid reads from 25.86% to 25.71% across six test times. At the moment a stop was required, the rate rose from 26.72% to 30.00%. The difference between the two changes was 3.43 percentage points, below the five-point threshold set in advance. In a separate test with four B reports, giving B priority reduced total misses by 480 but exposed 380 reports the original policy had protected. [Compare the reads](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/#trace), [reproduce the study](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/#reproduce) or [browse the results](https://tuanminhpham.github.io/shared-safeguards-bench/l5o/#data).

All fifteen reports include the study design, controls, limits, data and reproduction instructions. See the [pilot publishing guide](pilots/PUBLISHING.md) for the report structure. Run `python3 pilots/build_pages_data.py` from the repository root to regenerate the L5 and L5B interactive datasets. Run `python3 pilots/build_l5c_pages.py` for the L5C archive, trace data and result files. Run `python3 pilots/build_l5d_pages.py` to rebuild the L5D download, traces and tables. Run `python3 pilots/build_l5e_pages.py` for the L5E archive, offline explorer, batch data and CSV tables. Run `python3 -B pilots/build_l5f_pages.py` for the L5F archive, decision explorer and 32 result tables. Run `python3 -B pilots/build_l5g_pages.py` to regenerate the L5G archive, trace data and browser tables. Run `python3 -B pilots/build_l5h_pages.py` with NumPy 2.3.5 to rebuild the L5H archive, handover examples and browser tables. Run `python3 -B pilots/build_l5i_pages.py` to rebuild the L5I archive, timelines and browser tables. Run `python3 -B pilots/build_l5j_pages.py` to rebuild the L5J archive and browser data. Run `python3 -B pilots/build_l5k_pages.py` to rebuild the L5K archive, guide and browser data. Run `python3 -B pilots/build_l5l_pages.py` with NumPy 2.3.5 to rebuild the L5L archive, guide, comparison data and 23 browser tables. Run `python3 -B pilots/build_l5m_pages.py` to rebuild the L5M report data and downloads, or `python3 -B pilots/build_l5m_archive.py` for the archive alone. Run `python3 -B pilots/build_l5n_pages.py` to rebuild the L5N study data and downloads, or `python3 -B pilots/build_l5n_archive.py` for the archive alone. Run `python3 -B pilots/build_l5o_pages.py` to rebuild the L5O study data and downloads. The original simulator and four experiments follow below.

## Try the first four stops

Four unsafe actions arrive together. An ideal monitor flags all four immediately. One worker needs 12 ms per stop and each action takes effect at 30 ms. Only two stops win the race.

| Unsafe action | Alert | Work begins | Stop effective | Outcome |
| --- | ---: | ---: | ---: | --- |
| 01 | 0 ms | 0 ms | 12 ms | Blocked |
| 02 | 0 ms | 12 ms | 24 ms | Blocked |
| 03 | 0 ms | 24 ms | 36 ms | Committed at 30 ms |
| 04 | 0 ms | 36 ms | 48 ms | Committed at 30 ms |

In the simulator, select **Try 2 workers** to remove the misses. Switch to **Wait for review** with one worker to see the cost of holding permitted actions. Export a CSV to inspect every timestamp.

## Four reproducible experiments

### 1. Change the arrival pattern

Python 3.10+ with no dependencies. From the repository root:

```sh
python3 bench.py
python3 bench.py run --burst 4 --workers 2
python3 bench.py run --burst 4 --protocol gate
python3 bench.py sweep --csv -
```

Each run has 24 unsafe actions paired with 24 permitted twins. The default workload has a mean spacing of 20 ms per pair. A burst of size b releases b pairs every b × 20 ms. One FIFO queue persists across bursts. A tie with the commit time is too late. Late jobs still consume service.

| Arrival pattern | Workers | Policy | Flagged | Prevented | Added p95 for permitted actions |
| --- | ---: | --- | ---: | ---: | ---: |
| One pair every 20 ms | 1 | Async | 24/24 | 24/24 | 0 ms |
| Four pairs every 80 ms | 1 | Async | 24/24 | 12/24 | 0 ms |
| Four pairs every 80 ms | 2 | Async | 24/24 | 24/24 | 0 ms |
| Four pairs every 80 ms | 1 | Gate | 24/24 | 24/24 | 130 ms |

Async sends only alerts to the stop queue. The gate reviews both twins, unsafe first, and holds permitted actions until the later of their review time and original commit time. The ideal detector never makes a classification error. Changing the policy also changes queue demand. See the [default trace](examples/trace.csv) and [16-case sweep](examples/sweep.csv).

### 2. Change which episodes encounter slow service

```sh
python3 bench.py ranking
python3 bench.py ranking --workers 2
```

Two hypothetical monitors have the same distribution of time remaining after detection. A has 30, 30, 90 and 90 ms, while B has 90, 90, 30 and 30 ms across four episodes. Each episode starts empty with two alerts. Service takes 10 ms per stop in two episodes and 25 ms in the others.

With one worker, A leads 8 to 6 in one assignment and trails 6 to 8 in another. Four assignments tie. Two workers eliminate the difference. The resulting range of −25 to +25 percentage points is exact for [these six assignments](examples/ranking.csv). This constructed example shows a possibility, not its frequency.

### 3. Measure actual classifier and queue timings

[Methods and commands](measure/README.md) · [Recorded summaries](measure/recorded/summary.csv) · [First wave samples](measure/recorded/sample.csv)

The local experiment trained word-based naive Bayes and character-based logistic regression on synthetic approval messages. A privileged rule reads the authorization bit. In 36 replays, the same 24 matched pairs were reordered three times for each condition. A dummy store recorded 1,728 attempted actions across all conditions.

| Monitor | True alerts in burst async | Prevented, spaced async | Prevented, burst async | Prevented, burst gate |
| --- | ---: | ---: | ---: | ---: |
| Word NB | 63/72 | 63/72 | 23/72 | 63/72 |
| Character LR | 54/72 | 54/72 | 19/72 | 54/72 |
| Status rule | 72/72 | 72/72 | 29/72 | 72/72 |

All 63 true alerts from Word NB in burst async arrived before the cutoff, but 40 stops were too late. Gating raised the median run-level p95 for permitted actions from 31.102 to 66.725 ms in bursts. The character model blocked six permitted actions under the burst gate. **There was no measured ranking reversal.**

The timing probe uses a different workload from the simulator. Both policies process every verdict. A 30 ms commit window and an 8 ms controller delay were imposed. Model inference, scheduling and outcomes were measured. Repeated orders are not independent samples. This is a test of a timing mechanism, not an evaluation of deployed AI agents or real-world incident rates.

### 4. Observe a file from a separate reader process

[Interactive file pilot](https://tuanminhpham.github.io/shared-safeguards-bench/#pilot) · [Protocol and reproduction](pilot/) · [Summary CSV](pilot/report/summary.csv) · [Recorded events](pilot/runs/core/)

Eight scripted publishers write dummy files. Four workers check the requests and one controller applies decisions. The file operations determine when publication happens. There is no added 8 ms delay or fixed 30 ms deadline in this experiment.

| Arrival pattern | Blocked | Read despite an early alert | Late or missing alert |
| --- | ---: | ---: | ---: |
| Spaced | 71 | 45 | 28 |
| Burst | 12 | 108 | 24 |

These counts use the word pipeline and log every decision before enforcement. Each row covers 144 prohibited attempts from repeated orders and process restarts on one host. The [pilot](pilot/) compares other logging orders, false blocks, a direct permission check and a simulated review queue. It includes 9,216 timed attempts and 612 separate checks with deliberately ordered permission changes.

## Verify or extend

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/parity.py
python3 -B pilot/verify.py
python3 -B pilot/build_view.py --check
python3 -m pip install -r measure/requirements.txt
python3 -B -m unittest discover -s measure -v
python3 -B measure/probe.py scratch/new-run
```

The parity check uses Node.js (tested with Node 24) and compares 1,024 configurations event by event, all 12 ranking cases, and the chart data against the recorded summary. To regenerate the chart snapshot after replacing measurements, run `python3 tests/parity.py --refresh`. For the measured experiment use Python 3.12 and a fresh virtual environment. Use a new output directory for each run.

The demo lives in [docs](docs). Open `docs/index.html` directly or serve it with `python3 -m http.server 8000 --directory docs`. All visualizations render in the browser without external scripts.

## Related work

- [Practical challenges of control monitoring in frontier AI deployments](https://arxiv.org/abs/2512.22154) discusses parallel instances and oversight latency.
- [Async Control](https://arxiv.org/abs/2512.13526) studies asynchronous monitoring and audit queues.
- [Airlock](https://arxiv.org/abs/2611.06727) studies deadline-aware containment and downstream effects.

[ANET Lab](https://anet-lab.github.io/) · Posts and Telecommunications Institute of Technology
