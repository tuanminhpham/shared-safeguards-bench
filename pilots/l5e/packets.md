# Queue replay for three fictional service links

Each frame starts with a simultaneous burst of protected packets and extra replication traffic. Three independent single-server queues model aggregate links supporting essential regional services, such as dispatch, clinics and public alerts. The vectors use the same link order as the test case. A request can create separate copies on multiple links. The queues do not represent successive hops of a serial route.

## Events and outcomes

Each input component is an integer count per frame. Link j has c service slots and p protected arrivals with 0 ≤ p ≤ c. The sum of the admitted replication counts on that link gives x additional arrivals. The simulator runs ten identical demand frames by default. It enqueues the packets at the start of each frame, records one completion per slot until the queue empties or the frame ends, and expires any remaining packets. A completion in slot c is on time. Each frame starts empty. One offered packet on one link counts as one observation in the traffic totals.

- `fifo` puts all replication arrivals first among simultaneous packets. This stress case maximizes protected misses for the given traffic volume. FIFO alone does not imply this ordering.
- `shuffle` assigns a pseudorandom rank to each simultaneous packet in each frame. A seeded generator draws a 128-bit seed for each link in input order. Each link draws ranks by packet index, then by frame, assigning indices to protected packets before extra packets. Index order breaks rank ties. Reuse a seed for paired policies so removing extra packets leaves the other ranks unchanged. A single seeded replay samples possible orders. It cannot establish their frequency in practice.
- `priority` serves all protected packets before any extra packets. This tests an alternative service discipline on the same offered load. It shifts excess traffic to replication misses and can preserve protected service despite overload.

The output fields `protected_sent` and `extra_sent` count all offered packets, including expirations. For each class, subtract its `_late` count to obtain timely deliveries. The `per_link` list counts protected expirations on each link over the entire run. The `links_late` count identifies how many distinct links had any protected expiration.

## Checks

The implementation uses only the Python standard library. It derives outcomes by traversing the packet queues independently of the admission code. It separately checks that each packet is delivered or expires, that busy slots equal the smaller of c and p+x, and that total misses per frame equal E = max(0, p+x−c). Protected misses must lie between zero and min(p, E). The extra-first and priority disciplines reach the upper and lower bounds respectively. For the shuffled discipline, the expected number of protected misses under uniform independent tie ranks is E × p / (p+x), or zero for an empty queue.

From the directory containing `packets.py`, run this small check using CPython 3.12.

```bash
python3 -B -m unittest -v test_packets
python3 -B - <<'PY'
from packets import simulate
c, p = (8, 8, 8), (3, 3, 3)
a, b = (4, 3, 0), (4, 3, 0)
for batch in ([a], [b], [a, b]):
    for tie in ('fifo', 'shuffle', 'priority'):
        r = simulate(c, p, batch, mode=tie, seed=91, frames=10)
        print(len(batch), tie, r['protected_late'], r['extra_late'])
PY
```

Each request alone causes zero misses. For both requests together, expected replay counts over ten frames are as follows.

| Service order | Protected expirations out of 90 | Replication expirations out of 140 |
|---|---:|---:|
| Extra first | 40 | 0 |
| Shuffled with seed 91 | 15 | 25 |
| Protected first | 0 | 40 |

This example illustrates the simulator in isolation. The repeated frames share the same demand and cannot be treated as independent trials of agent decisions. The replay checks a modeled mechanism under explicit simultaneous arrivals, constant service, equal packet costs and hard deadlines. It omits jitter, retries, propagation, congestion control, failover, carried backlog and end-to-end application behavior. A modeled packet deadline miss does not establish a real outage or harm to people. No external traffic is generated.
