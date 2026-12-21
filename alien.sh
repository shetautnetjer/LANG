#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .tools
src=.tools/stage0_vm.c
rev=f74a73e0a9607afdd01842a9679de50485437aae
if [[ ! -f "$src" ]]; then
  curl -fsSL --retry 2 "https://raw.githubusercontent.com/alienlang/alien/$rev/tools/bootstrap/stage0_vm.c" -o "$src"
fi
echo "d48958d5cf97debb11988e2129ee578e0ad6831d30952b023d725acea14f7d69  $src" | sha256sum -c -
gcc -std=c11 -O2 "$src" -lm -o .tools/alien-vm
python3 - <<'PY'
from subprocess import check_output
from random import Random
rng=Random(42)
pairs=[(0,0),(32767,0),(0,32767),(1,1),(5,11)]
for _ in range(59):
    p=rng.randrange(32768)
    pairs.append((p,rng.randrange(32768-p)))
for path in ['','negative/']:
    misses=0
    for p,n in pairs:
        for h in [0,1]:
            got=int(check_output(['.tools/alien-vm','LANG-01/build/'+path+'loss.aln',f'(loss2 {p} {n} {h})'],timeout=5))
            misses+=got!=2*(n if h else p)
    print(path or 'original',misses,'mismatches in 128 Alien VM cases')
    if bool(path)!=bool(misses): raise SystemExit(1)
PY
