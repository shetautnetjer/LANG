#!/bin/bash
set -eu
cd "$(dirname "$0")"
python prepare.py
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python -m boros project train train.csv --engine portable --features cached observed current conflict --target action --task classification --group group --out "$tmp/net"
sha=$(sha256sum "$tmp/net/report.json" | cut -d' ' -f1)
python -m boros project verify "$tmp/net" --csv train.csv --engine portable --expect "$sha"
python - <<'PY'
import itertools
with open('full.csv','w') as f:
    print('cached,observed,current,conflict',file=f)
    for flags in itertools.product(range(2),repeat=4):
        print(*flags,sep=',',file=f)
PY
for data in full test; do
    python -m boros project predict "$tmp/net" "$data.csv" --expect "$sha" --out "$tmp/$data.json"
    cp "$tmp/$data.json" "$data.json"
done
cp "$tmp/net/"{recipe,report,transform}.json .
base64 "$tmp/net/model.bnet" > model.bnet.b64
python guard.py
