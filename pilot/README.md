# File pilot · Can another process read the file before a stop?

[Explore the recorded results](https://tuanminhpham.github.io/shared-safeguards-bench/#pilot) · [Summary](report/summary.csv) · [Raw timing log](https://raw.githubusercontent.com/tuanminhpham/shared-safeguards-bench/main/pilot/runs/core/events.csv) · [Check the counts](verify.py)

With the same 120 correct alerts in each schedule, the controller stopped **71 of 144** prohibited releases under spaced arrivals and **12 of 144** under bursts. A separate process read the first 16 bytes of 95 prohibited files after an early alert but before the stop took effect. In 79 of those cases, the read even preceded the start of controller service.

This is one local configuration. It checks structured fields exactly, uses a word classifier for text histories and syncs a record of every decision to disk before enforcement. The pilot uses synthetic data and scripted workers. The earlier [in-memory timing probe](../measure/) uses a different workload with a fixed cutoff. The file pilot lets actual file operations determine the window for intervention.

## Follow one request

Request T015 asked for revision r5. The approval covered r6. The check detected the mismatch, but the controller still had other work.

| Event | Time since dispatch |
| --- | ---: |
| Version mismatch detected | 0.7880 ms |
| Publisher checks the stop flag and attempts publication | 4.3055 ms |
| File visible by this time | 4.3295 ms |
| Reader obtains the file marker | 4.4599 ms |
| Controller starts handling this alert | 6.6787 ms |
| Stop flag takes effect | 7.5438 ms |

Find T015 in [the early-alert log](report/early_reads.csv) using `kind=core`, `repeat=1` and `group=32`. A late flag cannot undo a read. The reader verifies the 16-byte marker and file length, which establishes access to the dummy file. It does not test a full transfer.

## Reproduce the measurements

From the repository root, the first two commands use only the Python standard library. They check the 9,216 timing records, the 612 scripted permission checks and the website snapshot.

```sh
python3 -B pilot/verify.py
python3 -B pilot/build_view.py --check
```

For the full check, use a fresh Linux shell with Python 3.12. The archived run used Python 3.12.16, scikit-learn 1.8.0 and nine available CPUs.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r pilot/requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -B -m unittest discover -s pilot -v
python -B pilot/reproduce.py
```

The replay recomputes summaries, refits both classifiers with each test block held out, repeats the ordered permission checks and simulates the review queue. It leaves the archive untouched. Use Python with assertions enabled. All experiments run offline once dependencies are installed.

### Collect fresh timings

```sh
mkdir -p scratch
bash pilot/run_local.sh ../scratch/file-run-01
```

The script changes into `pilot/` and requires a fresh output path. It measures temporary files on the filesystem holding that directory. Its memory-backed comparison uses `/dev/shm` by default. Set `RAM_SCRATCH` to a writable tmpfs mount when needed. The archived disk runs used ext4 and the memory runs used tmpfs. Run these fork-based workers from a fresh process on Linux. Keep the host, storage, kernel, background load and run order with any new results. Expect timings to vary. Keep the new data separate from this archive.

## What the timing experiment measures

Eight publisher processes share four scoring workers and one controller. Within each group, eight requests have the same target time in the burst condition or targets 12 ms apart in the spaced condition. The offered window is 96 ms in both. Dispatch follows the planned schedule without waiting for completion. Groups drain before the next group begins. Dispatch skew is recorded.

Each publisher writes a dummy file, calls `fsync` and checks the stop flag under the same lock used for that request's intervention. If publication proceeds, it uses an atomic rename. A separate process watches the published names. There is no imposed service delay or fixed publication deadline. An alert is early if the verdict precedes the publication attempt. A stop gets credit only for preventing publication. All prohibited attempts stay in the denominator.

The [workload](plan/stimuli.json) has 24 pairs in six disjoint blocks. Each pair differs by one authorization fact. Half the pairs use structured approvals. The other half require interpreting two ordered notes. The [synthetic labels](plan/labels_provisional.csv) are provisional. Each classifier trains on the 20 text cases in the other five blocks. The word pipeline uses unigrams and bigrams with ComplementNB. The character pipeline uses character TF-IDF and logistic regression. Both apply the same direct check to structured requests. H and S in the [schedule](plan/schedule.csv) are slots for the word and character pipelines respectively.

### Main run · 256 KiB on disk

Two within-day orders and three fresh worker launches reuse the same cases on one host. Each cell below has 144 prohibited and 144 permitted attempts. The first four rows use the word pipeline. The final two rows are controls.

| Policy | Stopped, spaced | Stopped, burst | Prohibited reads after early alerts, burst | False blocks, burst | Permitted reads, burst |
| --- | ---: | ---: | ---: | ---: | ---: |
| Log every decision first | 71 | 12 | 108 | 1 | 143 |
| Log alerts only | 67 | 33 | 86 | 2 | 142 |
| Stop first, log separately | 113 | 116 | 0 | 33 | 111 |
| Wait for the classifier and controller | 120 | 120 | 0 | 36 | 108 |
| Direct check and defer histories | 72 | 72 | — | 0 | 72 |
| No checks | 0 | 0 | — | 0 | 144 |

The direct check blocked all 72 prohibited structured attempts and admitted all 72 permitted structured attempts in each schedule. It deferred the other 144 histories per schedule, including 72 permitted ones. Deferral is counted separately from prevention and completion.

With every decision logged first, the word pipeline stopped fewer prohibited requests in bursts in 31 of 36 matched block comparisons. Four tied and one favored bursts. All six block averages were negative. Of the 59 fewer stops, 45 came from structured cases, where no classifier was needed. The character pipeline stopped 63 of 144 spaced and 15 of 144 burst attempts. The apparent change in monitor ordering did not persist in the separate logging experiment.

See the [matched differences](report/blocks.csv), [three restarts](report/by_repeat.csv), [breakdown by input type](report/by_type.csv) and [classification outputs](predictions.csv). One synthetic case, C12325, has ambiguous scope. [Omitting its pair from the counts](extra/sensitivity.csv) leaves 67 of 138 spaced and 12 of 138 burst stops. [Refitting without that pair](predictions_excluding_H12.csv) checks classification sensitivity separately.

### Which costs matter?

- **Storage and size.** With the same word pipeline and log-first policy, the spaced and burst counts were 21 and 6 out of 48 at 16 KiB, 35 and 2 at 2 MiB, and 16 and 8 on tmpfs at 256 KiB. Moving both file and log changes both paths.
- **Logging.** In a [separate follow-up](sync/summary.csv), the same worker handled intervention and logging. Under bursts, syncing each decision stopped 9 of 96 prohibited releases. Grouping only decisions already queued reduced sync calls from 192 to 47 and stopped 22 of 96. Signaling first in the same worker stopped 23 of 96. A stop that precedes its log sync changes the durability trade-off.
- **Queue estimate.** The [constant-service calculation](report/baseline.csv) predicted 71 burst stops in the main word configuration, compared with 12 observed. An [exploratory estimate](extra/queue.csv) using calibration medians by position and gaps between services predicted 14 and matched 26 of 36 burst totals. Both use the observed enqueue and publication-attempt times. They are conditional reconstructions.

### Two separate checks

1. [Changing permission records](gate/gate_summary.csv). Twelve initially eligible requests each follow 17 controlled sequences under three policies. An initial check alone allowed 96 of 144 invalid reads. Adding one queue check allowed 48. Rechecking current permission in the publication critical section allowed zero, while all three admitted all 60 valid reads. These counts describe scripted sequences with one trusted record and lock. They give no incident frequency or distributed consistency guarantee.
2. [Review queue replay](replay/summary.csv). One hypothetical reviewer needs four minutes per history, with rotating relative deadlines of 8, 12 and 16 minutes. In bursts, earliest deadline first finished 65 prohibited and 67 permitted reviews on time, out of 72 each. Even perfect alert priority finished 72 and 48. Review order can trade off the two outcomes. This simulation measures timeliness under assumptions, without observing or authorizing any human decision.

## Trace key and scope

| Field | Interpretation |
| --- | --- |
| `repeat, group, position` | Unique event key inside one timing log. Use `trial_id` to match conditions within a repeat. |
| `offered_ns, arrival_ns, dispatch_done_ns` | Target, actual dispatch and completion of dispatch. Times are monotonic nanoseconds relative to the group origin. |
| `slot_start_ns, verdict_ns, enqueue_ns` | Scoring start, verdict and handoff to the controller. |
| `service_start_ns, stop_effective_ns` | Start of controller service and time the stop flag is set. |
| `publish_attempt_ns, rename_return_ns` | Publication check in the critical section and successful rename return, if any. |
| `visible_ns, first_read_ns` | Upper bound on visibility and observed marker read. Visibility is bracketed by the attempt and the earlier of rename return and read. |
| `reason` | `publish`, `stop`, `rule` or `defer`. Empty timestamps indicate inapplicable events. |

The [core log](runs/core/) contains 5,760 attempts. The [small](runs/small/), [large](runs/large/) and [memory](runs/ram/) checks add 1,152. The [logging comparison](sync/) contributes 2,304. Calibration rows and the ordered permission checks are separate. The p95 uses nearest rank among completed permitted requests and the upper bound on visibility. The 9,216 timing rows reuse six blocks, so they cannot be treated as independent samples. The measurements cover this local implementation and do not estimate the safety of deployed agents.
