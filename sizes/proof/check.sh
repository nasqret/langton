#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if command -v sha256sum >/dev/null;then sha256sum -c SHA256SUMS;else shasum -a 256 -c SHA256SUMS;fi
ulimit -c 0
export ELAN_TOOLCHAIN=leanprover/lean4:v4.28.0
lean --version | grep 'version 4.28.0'
out=$(mktemp -d)
cp ./*.lean "$out/"
cd "$out"
export LEAN_PATH="$PWD"
export LEAN_NUM_THREADS=1
for mod in SizeBase Sizes Result Cai Join;do
  lean -j1 --trust=0 -s262144 -o "$mod.olean" "$mod.lean"
done
leanchecker --fresh -v Join
echo "Replay complete in $out"
