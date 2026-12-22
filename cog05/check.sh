#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${EXE:?export EXE as the absolute path to the COG-04 adi-harness}"
[[ -x "$EXE" ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LANG_EXE="$tmp/persistent"
g++ -std=c++20 -Wall -Wextra -O3 ../LANG-01/persistent.cpp -lcrypto -o "$LANG_EXE"
"$EXE" self-test
sha256sum -c evidence.sha256
python learn.py
python audit.py | cmp - audit.json
python report.py | cmp - results.json
python capacity_report.py | cmp - capacity-results.json
cp -r repeat "$tmp/rep"
cp -r workers direct *.py protocol.aya "$tmp/rep/"
(
  cd "$tmp/rep"
  python learn.py
  python audit.py | cmp - "$OLDPWD/audit.json"
  python report.py | cmp - results.json
  python capacity_report.py | cmp - capacity-results.json
)
echo "COG-05 replay passed for both measurements"
