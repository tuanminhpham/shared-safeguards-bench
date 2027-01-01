#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for flag in avx512f avx512_vnni avx512_bf16 avx512vbmi;do
 grep -qw "$flag" /proc/cpuinfo || { echo "Missing CPU feature $flag. Use portable replay or build an explicitly different CPU variant." >&2; exit 2; }
done
mkdir -p avx2
cp setup.sh environment.sh requirements.txt build-requirements.txt avx2/
cp build-avx2.sh avx2/build.sh
bash avx2/setup.sh source
bash setup.sh source
