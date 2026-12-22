#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# All four paths are absolute: Swan checkout, Swan CLI, Spread Wings CLI, TypeScript CLI.
(cd ../lang04 && bash build.sh)
python invalidate.py
python proof.py | diff - proof.json
python caller.py "$@" | diff - caller.json
python file_guard.py "$1" "$4" | diff - coverage.json
