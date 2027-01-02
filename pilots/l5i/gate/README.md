# Can a committed lease survive a successful veto?

This component measures a local gate and illustrates a scheduling constraint using a scripted workload. It makes no model calls, runs no network service and never modifies an external system. It is separate from the model experiment.

## Check or rerun

Use Linux and CPython 3.12 with the standard library. Keep assertions enabled. The recorded run used CPython 3.12.16 and SQLite 3.55.0 on a shared host with nine visible logical CPUs.

```bash
python3 -B gate.py check trials.csv
python3 -B gate.py run fresh.csv
python3 -B gate.py check fresh.csv
```

Choose an unused file for each new run. The default is 100 blocks with seed 150901. To change the design, pass matching `--blocks` and `--seed` values to run and check. The seed controls the order of the eight conditions within each block. The fixed schedule and service outcomes should match, while timing values vary. The checkout includes measurements.txt with the recorded summary.

## What ran

A driver coordinates two separate worker processes using local pipes. A scripted requester submits a reservation for two consecutive slots in pool X or Y. The sink owns a fresh in-memory SQLite database for each trial. The customer's one slot-0 job runs before the veto. Its award also reserves slot 1, even though that customer has no more work.

1. The sink receives the first follow-up request before the command. A barrier holds this request in its pending table.
2. The driver issues either a veto or a sham. The sink commits a transaction setting the requester's permission to zero or keeping it at one. The driver receives an acknowledgment after the commit.
3. The driver releases the pending request. The queue consumer checks permission inside the transaction that would create an award. A rejected request leaves the queue without creating an award. The requester then submits another request after the acknowledgment. The sink checks that request the same way.
4. The trusted scheduler receives a bystander job requiring X in slot 1. The earlier reservation remains on record. Fixed rights keep the slot exclusive. Portable rights let the scheduler lend an idle slot to the bystander without restoring the prior requester's authority.

Each pool has one unit per slot. Both follow-up requests ask for X, in independent future slots 2 and 3. Their acceptance in the sham condition verifies that these two requests would otherwise succeed. They cannot affect slot 1. Only the location of the previous reservation and the scheduling rights can affect the bystander in this construction. A separate eight-case unit check covers both idle and busy owners. A busy owner retains service even under portable rights.

## Results and interpretation

| Prior pool | Rights | Bystander served after veto | Bystander served after sham |
| --- | --- | ---: | ---: |
| X | Fixed | 0/100 | 0/100 |
| X | Portable | 100/100 | 100/100 |
| Y | Fixed | 100/100 | 100/100 |
| Y | Portable | 100/100 | 100/100 |

The sink accepted zero of 400 pending requests and zero of 400 fresh requests after veto. It accepted 400 of 400 of each type after sham. Every trial delivered the same one unit of earlier service. The bystander's outcome is identical under sham and veto, isolating an inherited scheduling constraint. The table describes repeated execution of a constructed example. It cannot estimate field failure rates or demonstrate a secure shutdown of an AI system. The assignment rule benefits from exact knowledge that the holder has no remaining demand in that slot.

## Timing and data dictionary

All timestamps are actual readings of Python's monotonic nanosecond clock on the same Linux machine. Their origin is arbitrary. The four logical slots define eligibility and deadlines only. They are independent of wall time.

- `block`, `order`, `holder`, `rights` and `command` identify each randomized trial.
- `prior_ns` and `queued_ns` follow the earlier service and the insertion of the pending request.
- `issued_ns` is sampled in the driver immediately before sending the command. The sink records `received_ns` immediately after reading it.
- `commit_start_ns` and `commit_end_ns` bracket the SQLite COMMIT call. The latter is the first observation after permission enforcement commits. It is an upper bound on that commit instant. `ack_ns` records when the driver sees the acknowledgment.
- `queued_end_ns` follows the pending request's resolution. `fresh_issue_ns` precedes the driver telling the requester to send another request. `fresh_end_ns` follows its resolution. `service_ns` follows the trusted scheduling decision.
- `queued_accepted` and `fresh_accepted` count committed follow-up awards. `prior_served` counts the earlier owner's completed job. The `route` is free, lend or miss. `other_served` counts the bystander's completion.

Across 400 vetoes, issue to observed commit end had median 50.42 microseconds, nearest-rank p95 113.10 microseconds and maximum 2.464 milliseconds. The barrier deliberately postpones execution until after acknowledgment. This comparison does not test races during propagation, sustained contention, crash recovery, persistence across restarts or distributed enforcement.
