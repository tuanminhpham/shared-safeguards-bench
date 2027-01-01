# S6 packet-level transport check

This independent ns-3.44 simulation measures the transport component of a burst to a shared desk. It is a fixed full-duplex point-to-point stress test. It has no wireless channel, link outage, retransmission, route changes, cross traffic or physical vehicle model. A single deterministic burst is reused by design. Its 16 positions are workload ranks, not independent network trials.

## Timing

Sixteen logical sites on one ns-3 node use distinct simulated UDP ports. Their desk runs on the other node. The channel has 2,000,000 bit/s in each direction, 100 ms propagation and a 2,048-packet drop-tail device queue. The simulator uses seed 51041 and run number 1. At simulator second 1, the sender queues every request at the same timestamp, one complete request at a time in position order. This deliberately tests FIFO serialization, not packet-level fair sharing across sources. Each of the 64 datagrams per request contains 1,024 application bytes, including two bytes for site and sequence. No external network is used by the executable.

A request completes after all 65,536 application bytes arrive. On reception of its final packet, the desk immediately sends 512 application bytes to that site's port. These simulated acknowledgements probe an idle reverse path. They contain no model decisions or processing. In a downstream replay, add the measured reply time after processing rather than using the raw reply timestamp. If two responses begin less than 2.168 ms apart, the second must wait for serialization on the reverse link. The CSV times already include propagation.

All 1,024 data packets and all 16 replies arrived in order. Each packet adds 20 bytes of IPv4, 8 of UDP and 2 of PPP. The first and last complete uploads arrived at 0.369824 and 4.417184 s relative to the burst. A reply took 0.102168 s. A payload-only model puts the last upload at 4.294304 s, underestimating the burst duration by 122.88 ms.

* `packets.csv` records timestamps in ns relative to burst creation. Position and sequence start at zero.
* `uplink.csv` gives the time from burst to final byte of request and idle one-way reply latency in seconds.
* `test_link.py` independently verifies sequence, byte counts, each packet time and the summary projection with the Python standard library.

## Replay

Run these commands in the link directory. The first check is fully offline.

```bash
python3 -B test_link.py -v
sha256sum uplink.csv packets.csv
```

A fresh simulation uses Linux x86-64, CPython 3.12 with pip, a C++20 compiler and unzip. The reference used Debian 13, g++ 14.2.0 and CPython 3.12.16. The pinned PyPI wheel contains C++ headers and shared objects. Download it without Python wrapper dependencies. About 400 MB of temporary space is sufficient. Execution is single-threaded. The reference build and run used optional CPU affinity (`taskset -c 8`), which does not determine simulated time.

```bash
(
  set -euo pipefail
  src=$PWD
  work=$(mktemp -d)
  echo "$work"
  cd "$work"
  python3 -m pip download --only-binary=:all: --no-deps --require-hashes -r "$src/ns3-linux-x86_64.txt"
  unzip -q ns3-*.whl 'ns3/include/*' 'ns3/lib64/*'
  bash "$src/build.sh"
  cmp uplink.csv "$src/uplink.csv"
  cmp packets.csv "$src/packets.csv"
  sha256sum uplink.csv packets.csv
)
```

Expected digests

```text
45f5b8ef13dd949e24cf8ebe7eb0a0922f9e3dce05faa7d2b656248e2c827645  uplink.csv
bb4493b4f9f7f3e6d48987c7805d82d418fd23939c62dcea71e9b305f746d490  packets.csv
```
