#!/usr/bin/env bash
# Run in a clean Linux terminal on the intended storage device. No network.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
dest="${1:?Please choose a fresh relative or absolute output directory}"
mkdir "$dest"
python -B -m unittest discover -v
python -B pilot.py "$dest/runs/core" core
python -B pilot.py "$dest/runs/small" small
python -B pilot.py "$dest/runs/large" large
python -B pilot.py "$dest/runs/ram" ram --scratch "${RAM_SCRATCH:-/dev/shm}"
python -B compare_sync.py "$dest/sync"
python -B evaluate.py "$dest/runs" "$dest/report"
python -B diagnostic.py "$dest" "$dest/extra"
python -B gate_test.py "$dest/gate"
python -B replay_local.py "$dest/replay"
