#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -std=c++20 -Wall -Wextra ../LANG-01/incremental.cpp -o incremental
[[ -x ../lang02/states ]] || bash ../lang02/smoke.sh
python3 bench.py --small >/dev/null
python3 crosscheck.py
python3 report.py | diff - results.txt
rc=0
./incremental ../lang02/models/refresh_{ok,bug,ok}.aya >/dev/null || rc=$?
test "$rc" = 12
