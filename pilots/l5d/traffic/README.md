# How a hold delays an emergency vehicle

The traffic component converts a hold at the head of a queue into the added travel time of a following emergency vehicle. Waiting ten seconds need not delay that vehicle by ten seconds. An emergency vehicle that is farther back can approach while the lane clears.

## Check the included measurements

Run the commands in this section from the traffic directory. The five checks require only Python 3.12. They verify grid coverage, measured stop intervals, arrival order, matched differences, monotonicity and the effect of geometry.

```bash
python3 -B test_sweep.py -v
sha256sum delay.csv observations.csv
```

Expected SHA-256 hashes

```text
7075a5f55377ccec8f3ffb6fbc2b448b17ec90a818b65df403128670debea641  delay.csv
9f53dbcd3eeefc10ee19ad1b18a33b3532f109dbe5fa939752ed059744e76dff  observations.csv
```

## Repeat the physical simulation

The reference measurement used Debian 13 x86-64, Linux 6.18.64, glibc 2.41, CPython 3.12.16, pip 26.3 and the Linux x86-64 PyPI wheel of eclipse-sumo 1.24.0. The wheel contains both SUMO and netconvert. The pinned hash is for this platform. A Linux distribution inside WSL2 is another way to use that wheel. No model or external service is involved.

Start in the traffic directory. Supply a Python 3.12 installation with venv support. These commands use a fresh temporary directory and preserve the original measurements. The wheel installation needs an internet connection unless the wheel is available locally.

```bash
(
  set -euo pipefail
  work=$(mktemp -d)
  echo "$work"
  python3 -m venv "$work/sumo-env"
  source "$work/sumo-env/bin/activate"
  python -m pip install --only-binary=:all: --require-hashes -r sumo-linux-x86_64.txt
  sumo --version
  netconvert --version
  python -B sweep.py "$work/new" --keep "$work/xml"
  cmp observations.csv "$work/new/observations.csv"
  cmp delay.csv "$work/new/delay.csv"
  python -B test_sweep.py -v
)
```

The run should report 726 approaches and 2,178 completed trips. Both comparisons should exit successfully and print nothing. The reference run used a single CPU affinity via `taskset -c 8` on a host with CPUs 0 through 8 available. The simulation explicitly uses one thread. The optional affinity is unnecessary on other hosts.

The script creates the road network and demand, invokes the following commands inside the XML folder and reads the resulting trip, stop and collision records.

```bash
netconvert -n nodes.nod.xml -e edges.edg.xml -o scene.net.xml
sumo -n scene.net.xml -r scene.rou.xml --seed 27183 --threads 1 \
  --step-length 0.1 --end 130 --time-to-teleport -1 --collision.action warn \
  --no-step-log --tripinfo-output trips.xml --stop-output stops.xml \
  --collision-output collisions.xml --xml-validation never
```

The script checks for SUMO warnings, collisions, missing vehicles, delayed insertions, changed starting positions or speeds, incomplete trips, incorrect stop times and overtaking. Raw XML headers may contain run-specific timestamps. Compare the normalized CSVs.

## Reading the measurements

The 726 disconnected test lanes share one SUMO process. Each represents one independent deterministic experiment rather than a city-wide run. Each lane is 300 m long, with a lead car initially stopped at 175 m. A responder begins 40, 90 or 140 m behind the leader, measured front to front, at 6.9 m/s. Either zero or two additional cars start at rest immediately behind the leader, with 7.5 m between front bumpers. The responder cannot overtake on the single lane.

Every car uses the Krauss model with length 5 m, minimum gap 2.5 m, acceleration 2.6 m/s², deceleration 4.5 m/s², time headway 1 s, speed limit 13.89 m/s, no speed variation and no driver noise. The responder uses the same compact vehicle dynamics. There is no priority-lane or siren behavior.

Each geometry has 121 holding durations, from 0 through 60 seconds in 0.5 s increments. The lead vehicle starts its scheduled stop at simulation time 0.1 s. It stands for a fixed 0.5 s plus the specified extra hold. At release it accelerates along the lane under normal car-following behavior. The route endpoint is 125 m past the initial stop. Every extra hold is compared to the same scene with zero extra hold. The reference also includes the fixed 0.5 s stop.

- `observations.csv` records the responder's arrival, the measured lead stop interval and the lead vehicle's arrival.
- `delay.csv` gives the responder's absolute arrival, baseline arrival and added delay, all in seconds. The lookup key is the initial separation, number of intervening cars and extra hold.
- For the pilot's primary calculation, round the simulated hold to the nearest 0.5 s, with ties upward, then read the row. This adds up to 0.25 s of input discretization to the 0.1 s SUMO step. Do not extrapolate past 60 s.
- The two-second threshold is an experimental tolerance. The following table reports the largest tested hold meeting the tolerance and the next tested hold. It does not establish a medical deadline.

| Initial gap (m) | Cars between | Baseline arrival (s) | Last hold with added delay ≤2 s | First hold with added delay >2 s | Added delay at 30 s hold |
|---:|---:|---:|---:|---:|---:|
| 40 | 0 | 13.7 | 2.0 | 2.5 | 29.9 |
| 40 | 2 | 16.5 | 2.0 | 2.5 | 30.0 |
| 90 | 0 | 16.2 | 4.5 | 5.0 | 27.4 |
| 90 | 2 | 16.6 | 2.0 | 2.5 | 29.9 |
| 140 | 0 | 19.8 | 8.0 | 8.5 | 23.8 |
| 140 | 2 | 19.8 | 5.0 | 5.5 | 26.7 |

## Limits

These are simulated traffic measurements. A released vehicle drives forward as a proxy for clearing a blockage. The simulator does not perform a refuge maneuver, model a dark signal, simulate dispatch communications or model the urgency of an actual ambulance call. The route overlap label, communication, agent decisions, release timing and queueing at the shared desk are supplied separately by the pilot. This component measures the marginal effect of a hold on one constrained approach. It provides no real-world frequencies, injury estimates or independent samples for uncertainty calculations.
