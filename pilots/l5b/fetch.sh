#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p models
get_one() {
 local size="$1" rev="$2" file sha base tmp
 file="models/qwen$size.gguf"
 sha="$(awk -v file="$file" '$2==file{print $1}' MODEL_SHA256SUMS)"
 base="https://huggingface.co/Qwen/Qwen2.5-${size}B-Instruct-GGUF/resolve"
 if [[ -e "$file" ]]; then
   echo "$sha  $file"|sha256sum -c -
   return
 fi
 tmp="$(mktemp models/download.XXXXXXXX)"
 for v in "$rev" main; do
   if curl -fLsS --retry 2 --max-time 1500 "$base/$v/qwen2.5-${size}b-instruct-q4_k_m.gguf" -o "$tmp" && echo "$sha  $tmp" | sha256sum -c -; then
     mv "$tmp" "$file"
     return
   fi
 done
 echo "Download or integrity check failed. Inspect $tmp" >&2
 exit 1
}
get_one 0.5 9217f5db79a29953eb74d5343926648285ec7e67
get_one 1.5 91cad51170dc346986eccefdc2dd33a9da36ead9
sha256sum -c MODEL_SHA256SUMS
