#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P=${P:-python3}
"$P" -B -m unittest -v test_study test_transport
"$P" -B traces/traffic/test_sweep.py -v
"$P" -B traces/link/test_link.py -v
