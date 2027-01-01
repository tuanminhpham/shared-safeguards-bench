#!/usr/bin/env bash
# Build the exact llama-cpp-python release on Linux x86-64, CPU only.
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
export PIP_DISABLE_PIP_VERSION_CHECK=1
P="${P:-python3}"
if [[ "${1:-source}" != source || $# -gt 1 ]]; then
    echo 'Usage: P=python3.12 bash setup.sh source' >&2
    exit 2
fi
"$P" - <<'PY'
import platform, sys
print(sys.version, platform.platform())
if sys.version_info[:2] != (3,12) or platform.machine() != 'x86_64' or sys.platform != 'linux':
    raise SystemExit("Use CPython 3.12 on Linux x86-64 for this CPU build.")
PY
for tool in gcc g++ make; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
for opt in avx2 fma f16c bmi2; do
    grep -qw "$opt" /proc/cpuinfo || { echo "Missing CPU feature $opt" >&2; exit 1; }
done
if [[ -e .venv ]]; then
    echo "A virtual environment is already present. Activate it or build in a fresh copy." >&2
    exit 2
fi
"$P" -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt -r build-requirements.txt
bash build.sh
python -m pip check
python -m pip list
