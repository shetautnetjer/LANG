#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
(cd ../lang04 && bash build.sh)
g++ -std=c++20 -O2 -Wall -Wextra smt.cpp -o smt
lean Safety.lean
python formal.py | diff - formal.json
python audit.py
python bridge.py | diff - bridge.json
