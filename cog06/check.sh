#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export LANG_EXE="$work/persistent"
g++ -std=c++20 -O2 "${LANG_SOURCE:-../LANG-01}/persistent.cpp" -lcrypto -o "$LANG_EXE"
export HUMPS35="$(realpath "${HUMPS35:?set HUMPS35 to pyhumps v3.5.0 humps/main.py}")"
cp run.py audit.py follow.py decisions.txt "$work/"
(cd "$work" && python audit.py && python follow.py)
for f in arm{0..5}.txt history.json results.json follow.json model.b64; do cmp "$f" "$work/$f"; done
echo "COG-06 replay passed"
