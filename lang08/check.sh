#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=${1:?supply archive directory}
python fetch.py "$root"
python merges.py "$root" | diff - merges.json
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python compare.py "$root" > "$work/result.json"
python - "$work/result.json" <<'PY'
import json,sys
old,new=[json.load(open(p)) for p in ('results.json',sys.argv[1])]
for x in [old,new]:
    x.pop('ms')
    for r in x['rows']: r.pop('ms')
assert old==new
print('Same decisions and fault counts on replay')
PY
