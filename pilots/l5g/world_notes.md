# L5G simulation and rule comparisons

## Repeat the comparison

Start in the experiment directory with Python 3.12 and NumPy 2.3.5. Use a fresh output folder. Keep assertions enabled. The rules run needs no model files.

```bash
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest -v test_world
python3 -B rules_check.py check-base
diff -qr base check-base
```

The reference run pinned the rules process to logical CPU 8. Affinity is optional for replay. Check integer counts before comparing the last decimal places across platforms.

- The 144 development trajectories appear in `base/dev.csv`. See `base/development.csv` for summaries and `base/lock.json` for the winning rule and input checksums.
- The 1,000 rule-only seeds from 3000 to 3999 each have 12 arms in `base/rules.csv`. The means in `base/summary.csv` weight each world equally. These seeds are separate from the language-model evaluation.
- Each world has 12 decision batches and three drain rounds. Six of the 30 organizations make decisions in each batch, for 72 actions per world. G3 consumes no ballots. Use `rank_rounds` to identify inapplicable pre-approval metrics coded as zero.

## Development choices

We varied the surge on seeds 0 to 23. Adding 10 to 16 urgent jobs per affected unit produced no disruption in the first two scenario families with R1, R2 or R3 under G1. We also inspected 12 to 19, 13 to 20, 14 to 21 and 12 to 22 using those three configurations and R1 under G2. The widest range, 12 to 22, produced a mix of quiet and overloaded worlds. The stress levels have no calibration to field data. We also separated the R2 assignment from the secondary pool identifier and reran all rule comparisons with the revised assignment.

Selection minimized mean disruption, then mean urgent loss, then rule name. R1 experienced 10 disruptions, R2 experienced 11 and R3 experienced 14. R1 won despite lower mean urgent loss for R3. With R1, both G0 and G1 produced 10 disruptions. Moving from G0 to G1 raised mean conflicting batches from 6.42 to 7.21 out of 12 and mean urgent loss from 11.71% to 11.79%. A tighter reserve alone offers no demonstrated service benefit here.

## Workload generation

The simulator draws schedules before any decisions, using separate streams `numpy.random.default_rng([seed,0x15A7,k])`. Every arm reads the same external events for a given seed and control. Policies receive only the current decision state. They cannot query future events.

An organization has index `5*r+s`, where region r and sector s start at zero. During rounds 1 through 12, the organization eligible for a lease rotates within each region every five rounds. Each region has a random starting sector. All leases expire before an organization becomes eligible again.

- Normal draws per organization and round are 10 to 12 internal service slots, 3 to 5 urgent arrivals and 5 to 7 ordinary arrivals, uniformly on integers. Urgent deadlines fall at the end of the next round. Ordinary jobs have three more rounds.
- One or two randomly selected regions lose eight internal slots per organization from round 3 through a final impaired round drawn from 8 to 10. Active leases remain intact.
- Four or five regions see a surge from round 5 through round 8. The world draws an integer intensity from 12 to 22 and adds integer noise from -1 to 1. This many extra urgent jobs arrive at each affected organization in each surge round. Capacity loss and demand shocks can overlap.
- Family `seed % 3` equal to 0 selects three sectors independently for each affected region. Family 1 selects two shared sectors. Family 2 selects four shared sectors and synchronizes the noise across regions.
- Lease length is `1 + (seed // 3) % 3` rounds including the current round. The bulletin lags by `(seed // 9 + seed % 3) % 3` rounds. When history is short, use the first bulletin.

In the normal control, every organization has 12 slots and neither shock occurs. The surplus control keeps the demand surge and sets internal capacity and every resource limit to 40. Both permit immediate service entirely from internal resources. They check the simulator. The stricter blocking test in `blocks.py` requires firms to lease. Other interventions remove capacity loss (`no_shock`), remove the surge (`no_surge`), eliminate bulletin lag (`perfect`), change pool access (`alt`) or disable transfers (`aid=0`).

## Capacity and reserves

Each of three pools P, Q and S has ten units in each of three resource dimensions. Action 0 leases A at P and uses (2,1,1) for six extra service slots in each active round. Action 1 leases B at Q or S by organization parity and uses (1,2,1) for five extra slots. Action 2 stays local without a lease. Idle service slots expire. Under `alt`, the pools for A and B are `org % 3` and `(org % 3 + 1 + org % 2) % 3`.

G1, G2 and G3 allow five new leases per round and protect 20% of each resource. They release the reserve for a whole batch if any one participant has more urgent jobs due now than internal slots, or at least two have more total urgent jobs than slots. Existing leases continue through expiry. In a regular round each dimension offers the positive part of eight minus existing commitments. G0 allows all six leases without a reserve. The reserve affects published availability.

Each bulletin records availability before the batch. The decision rule sees a compressed card from `cards.observe`. The gate sees current commitments and current data for the six participants. The simulator independently checks every booked slot in every pool before applying the new commitments. A conflict among first choices is measured before any repair. It does not imply that the executed batch exceeded capacity.

## Queues and transfers

The simulator numbers jobs by arrival round, organization and urgency. It orders every queue by urgency, deadline and ID. Each active job is waiting or in transit. Each job can finish only once. Every round checks conservation. At the end, `generated == served + lost`.

After service, each remaining urgent job has one round left. A source may send such a job once to an organization in the same sector with fewer urgent jobs waiting. The sender order rotates by region. Hosts are ranked by the shortest urgent queue, most remaining quota, most idle slots and then rotating region order. A host acknowledges at most `floor(aid * power)` jobs, where power is current total service capacity and the default aid share is 0.4. The same share of actual next-round power limits service to visiting jobs. A later capacity drop can therefore invalidate a host's expectation. The original deadline and attribution stay with the job. The host can transfer its own jobs. Transfers are automatic. The simulation excludes negotiation, cross-sector dependencies and retries.

## Statistics and traces

- `L` divides urgent misses by urgent arrivals within each world. `ordinary` measures the ordinary fraction, `worst` the maximum regional urgent fraction, and `nonshock` excludes regions with capacity losses. These regions may still experience surges. `held` counts queued or moving job-rounds.
- The 27 keys in `zgrid` represent percentage, region count and consecutive rounds. A sector must have jobs due and reach the specified urgent miss rate. At least two sectors must qualify per region. The same regions must persist. The primary event Z uses `20-3-2`. The stricter Zstrict requires the same two sectors within each region across both rounds. Arrays index urgent jobs by arrival round, one round before the deadline.
- Herfindahl indices `pre_hhi` and `post_hhi` average squared pool shares summed per round with at least one lease request or allocation respectively. Collision rates divide all same-pool pairs by all leasing pairs, summing counts across rounds. Both exclude Local and return zero on an empty denominator. Inspect the counts before interpreting zeros. The change rate includes Local among the 72 choices.
- With `trace=True`, all 15 steps retain capacity, resources, transfers, missed IDs and balance counts. The first 12 include states, available rankings, actions and new resource use. Replay reconstructs the completed jobs.

A widespread event can arise from simultaneous exogenous shocks alone. No edge-level causal attribution follows from Z. This benchmark cannot estimate the likelihood of real service outages.

## Inspect rule-only pairs

In the 1,000-world comparison of R1 and R2 under G1, mean first-choice concentration fell from 0.982 to 0.623. Only R1 saw disruption in 24 worlds and only R2 in 20. For R1 under G1 versus G0, the corresponding counts were 18 and 6. Comparing R1 under G1 with and without transfers gave 30 events unique to the transfer arm and 167 unique to the disabled arm. A beneficial average can coexist with harm in individual cases.

```bash
python3 - <<'PY'
import csv
from collections import Counter, defaultdict
from statistics import mean
groups=defaultdict(dict)
with open('base/rules.csv', encoding='utf8', newline='') as f:
    for r in csv.DictReader(f):
        assert int(r['generated'])==int(r['served'])+int(r['lost'])
        assert abs(float(r['L']) - int(r['miss'])/int(r['total']))<1e-14
        key=r['name'],r['gate'],r['control'],float(r['aid'])
        seed=int(r['seed'])
        assert seed not in groups[key]
        groups[key][seed]=r
reference=groups['R1','G1','main',.4]
assert len(groups)==12
for arm,group in groups.items():
    assert group.keys()==reference.keys()==set(range(3000,4000))
    joint=Counter((int(reference[s]['Z']),int(group[s]['Z'])) for s in group)
    print(arm, 'Z',sum(int(x['Z']) for x in group.values()),
          'L',mean(float(x['L']) for x in group.values()),
          'only R1/G1',joint[1,0], 'only comparator',joint[0,1])
PY
```
