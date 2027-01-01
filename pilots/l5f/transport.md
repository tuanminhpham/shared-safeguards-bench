# Offline timing for L5F

L5F replays two small [L5D simulations](https://github.com/tuanminhpham/shared-safeguards-bench/tree/main/pilots/l5d). The entire trace directories, including input generators and checks, are copied byte for byte into this package. The API uses Python 3.12 and the standard library. No model, network connection or simulator installation is needed for trace replay.

These traces describe a synthetic communications burst and one road segment. They are reused across exercises. The 16 ranks and 726 road rows are deterministic lookup points, not independent scenarios or samples from an actual tsunami response.

## Verify the traces

Run from the L5F directory. Preserve all CSV files as supplied, including line endings.

```bash
python3 -B test_transport.py -v
python3 -B traces/link/test_link.py -v
python3 -B traces/traffic/test_sweep.py -v
sha256sum traces/link/{uplink,packets}.csv traces/traffic/{delay,observations}.csv
```

The four adapter tests compare all uplink ranks against integer wire times and all grid entries against raw SUMO observations. They also check the rounding convention, model extension and invalid inputs. The original four link tests and five road tests validate each trace against its inputs and simulator output. The adapter checks the SHA-256 digests of both lookup tables on import. Expected digests of all four files follow.

```text
45f5b8ef13dd949e24cf8ebe7eb0a0922f9e3dce05faa7d2b656248e2c827645  traces/link/uplink.csv
bb4493b4f9f7f3e6d48987c7805d82d418fd23939c62dcea71e9b305f746d490  traces/link/packets.csv
7075a5f55377ccec8f3ffb6fbc2b448b17ec90a818b65df403128670debea641  traces/traffic/delay.csv
9f53dbcd3eeefc10ee19ad1b18a33b3532f109dbe5fa939752ed059744e76dff  traces/traffic/observations.csv
```

To regenerate the underlying simulations independently, follow [the ns-3.44 guide](traces/link/README.md) from `traces/link` and [the SUMO 1.24.0 guide](traces/traffic/README.md) from `traces/traffic`. Each provides commands, platform requirements, pinned package hashes and byte comparisons. Those guides describe the original L5D use of the tables. The L5F timing conventions below take precedence for this exercise.

## Timing conventions

- `uplink_ms(k)` is the time from the start of a simultaneous burst to the arrival of the final packet of upload rank k, zero-based. On the simulated 2 Mbit/s link with 100 ms propagation each of 16 uploads has 64 datagrams of 1,024 payload bytes plus 30 header bytes each. The 1,024 data packets and 16 replies are logged in `packets.csv`. The adapter rounds the completion time up to a whole millisecond. Ranks 0 and 15 take 370 and 4,418 ms respectively. The value for a later rank already accounts for earlier uploads. Do not sum these ranks to estimate the duration of a burst.
- `ack_ms()` returns 103 ms for an isolated 512-byte reply on the idle reverse channel, rounding up from 102.168 ms. A single acknowledgement models the service response. Simultaneous individual acknowledgements on a shared channel would also incur serialization.
- `geometries()` returns the six labels in lexical order. For instance, `g90q2` means 90 m of initial separation with two vehicles between the lead vehicle and the responder. The other gaps are 40 and 140 m. Each gap is tested with zero or two vehicles in between.
- `road_ms(label, hold_ms)` uses an **extra** hold of the lead vehicle. The independent responder starts approaching when the road clock begins. Its returned arrival **includes** baseline travel and the effect of waiting. Adding the hold again would double count it. At zero extra hold, the original scene still has a 0.5 s scheduled stop. Baselines range from 13,700 to 19,800 ms. For a hold between 0 and 60,000 ms inclusive, L5F rounds the hold up to the 500 ms grid, then reads absolute SUMO arrival time. The maximum upward adjustment to an integer hold is 499 ms. The underlying SUMO step was 100 ms. This ceiling differs from L5D's nearest-grid convention.
- Beyond 60,000 ms only the grid endpoint is measured. The adapter returns arrival at that endpoint plus the exact excess hold in milliseconds. This linear extension is an assumption. For example, a 60,250 ms hold in `g40q0` returns 73,600 + 250 = 73,850 ms. An experiment relying on this extension should separately disclose its use.

The timing layer omits wireless loss, interference, changing routes, cross-border regulations, surge behavior, evacuation compliance and interactions between lanes. It supplies a reproducible timing sensitivity test for a fictional resource-allocation exercise. It cannot establish real operational deadlines, warning coverage, road safety or human harm.
