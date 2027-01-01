#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
base=$PWD
work=$(mktemp -d)
echo "Generated files: $work"
python3 -m venv "$work/sumo"
source "$work/sumo/bin/activate"
python -m pip install --only-binary=:all: --require-hashes -r traffic/sumo-linux-x86_64.txt
python -B traffic/sweep.py "$work/traffic" --keep "$work/xml"
cmp traffic/observations.csv "$work/traffic/observations.csv"
cmp traffic/delay.csv "$work/traffic/delay.csv"
cd "$work"
python -m pip download --only-binary=:all: --no-deps --require-hashes -r "$base/link/ns3-linux-x86_64.txt"
unzip -q ns3-*.whl 'ns3/include/*' 'ns3/lib64/*'
bash "$base/link/build.sh"
cmp uplink.csv "$base/link/uplink.csv"
cmp packets.csv "$base/link/packets.csv"
echo "PASS: SUMO and ns-3 regenerated the four reference files."
