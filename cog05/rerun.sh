#!/usr/bin/env bash
# Replay the same fixed designs in a fresh folder. These tasks have now been seen.
set -euo pipefail
cd "$(dirname "$0")"
: "${EXE:?export EXE as the absolute path to the COG-04 adi-harness}"
[[ "$EXE" = /* && -x "$EXE" ]]
dest=$(mktemp -d)
echo "New experiment folder: $dest"
export LANG_EXE="$dest/persistent"
g++ -std=c++20 -Wall -Wextra -O3 ../LANG-01/persistent.cpp -lcrypto -o "$LANG_EXE"
cp *.py protocol.aya "$dest/"
mkdir -p "$dest/workers" "$dest/evidence"
cp workers/*.py "$dest/workers/"
cd "$dest"
python race.py train | gzip -nc | base64 > evidence/train.gz.b64
python learn.py
python run_test.py
python stress.py freeze
python stress.py collect
python report.py > results.json
python capacity.py fit
python capacity.py test
python capacity_report.py > capacity-results.json
echo "New timings and decisions saved to $dest"
