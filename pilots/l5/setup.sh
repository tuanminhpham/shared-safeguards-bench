#!/usr/bin/env bash
set -euo pipefail
unset PYTHONOPTIMIZE
cd "$(dirname "$0")"
VENV="${VENV:-.venv}"
if [[ -e "$VENV" ]]; then echo "Choose a fresh VENV directory"; exit 2; fi
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import sys; print(sys.version); assert sys.version_info[:2]==(3,12)'
case "${1:-clean}" in
  existing)
    "$PYTHON" -m venv --system-site-packages --without-pip "$VENV"
    ;;
  clean)
    "$PYTHON" -m venv "$VENV"
    "$VENV/bin/python" -m pip install --disable-pip-version-check -r requirements.txt
    ;;
  wheels)
    "$PYTHON" -m venv "$VENV"
    "$VENV/bin/python" -m pip install --no-index --find-links="${WHEELS:-./wheels}" -r requirements.txt
    ;;
  *) echo "choose clean, wheels or existing"; exit 2;;
esac
"$VENV/bin/python" -B - <<'PY'
from importlib.metadata import version
from pathlib import Path
import sys
for line in Path("requirements.txt").read_text().splitlines():
 name,v=line.split("==")
 print(name,version(name))
 assert version(name)==v
import numpy, scipy, sklearn
from scipy.optimize import milp
print("HiGHS via SciPy available",sys.prefix!=sys.base_prefix)
PY
