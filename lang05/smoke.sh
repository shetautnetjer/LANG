#!/bin/bash
set -eu
cd "$(dirname "$0")"
(cd ../lang04 && bash build.sh)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
pin=$(python3 restore.py "$d/base")
for model in A B; do
    for mode in resume fresh; do
        args=()
        if [ "$mode" = resume ]; then args=("$d/base" "$pin"); fi
        code=0
        ../lang04/persistent "$mode" "$model.aya" "${args[@]}" >"$d/$model-$mode" || code=$?
        if [ "$model" = A ]; then test "$code" = 0; else test "$code" = 12; fi
    done
done
python3 - "$d" <<'PY'
import json,sys,pathlib
for name in 'AB':
    a,b=[json.loads((pathlib.Path(sys.argv[1])/(name+'-'+mode)).read_text()) for mode in ('resume','fresh')]
    assert (a['failed'],a['trace'])==(b['failed'],b['trace'])
    print(name,a)
PY
python3 pack.py 9 >/dev/null
