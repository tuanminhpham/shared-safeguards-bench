#!/usr/bin/env bash
# Run from a clean working directory with ns3/{include,lib64}.
set -eu
src=$(cd "$(dirname "$0")" && pwd)
lib="$PWD/ns3/lib64"
g++ -std=c++20 -O0 -I"$PWD/ns3/include" "$src/uplink.cc" \
    -L"$lib" -Wl,-rpath,"$lib" -lns3.44-point-to-point -lns3.44-internet \
    -lns3.44-network -lns3.44-core -o uplink
./uplink
