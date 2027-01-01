#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source environment.sh
export PIP_DISABLE_PIP_VERSION_CHECK=1
P="${P:-python3}"
"$P" - <<'PY'
import platform,sys
if sys.version_info[:2]!=(3,12) or platform.machine()!='x86_64' or sys.platform!='linux':
    raise SystemExit('Use Linux x86_64 and CPython 3.12.')
PY
for tool in gcc g++ make curl taskset;do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2;exit 1; }
done
install_build() {
  local kind=$1 extras='' build='build-avx2.sh'
  if [[ "$kind" == fast ]];then
    extras='avx512f avx512bw avx512vl avx512dq avx512_vnni avx512vbmi avx512_bf16'
    build='build.sh'
  fi
  for opt in avx2 fma f16c bmi2 $extras; do
    grep -qw "$opt" /proc/cpuinfo || { echo "Missing CPU feature $opt" >&2; exit 1; }
  done
  local path="env/$kind"
  [[ ! -e "$path" ]] || { echo "Refusing to reuse $path"; exit 1; }
  mkdir -p "$path"
  cp "$build" "$path/"
  "$P" -m venv "$path/.venv"
  "$path/.venv/bin/python" -m pip install --only-binary=:all: -r requirements.txt -r build-requirements.txt
  bash "$path/$build"
  "$path/.venv/bin/python" -m pip check
}
case "${1:-both}" in
  fast|base) install_build "$1";;
  both) install_build fast; install_build base;;
  *) echo 'Usage: bash setup.sh [fast|base|both]';exit 2;;
esac
