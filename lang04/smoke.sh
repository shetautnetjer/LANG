#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash build.sh
python3 checks.py
python3 suite.py smoke >/dev/null
python3 report.py | diff - results.txt
