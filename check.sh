#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PWD/.tools/lean-4.19.0-linux/bin:$PWD/.venv/bin:$PATH"
lean --version | grep 'version 4.19.0,'
z3 --version | grep 'version 4.13.3 '
g++ -dumpfullversion
cd LANG-01
bash run.sh
lean build/Loss.lean
echo 'Lean accepted integer identity'
if lean build/negative/Loss.lean >build/negative/lean.log 2>&1; then exit 1; fi
grep -q 'omega could not prove' build/negative/lean.log
echo 'Lean rejected mutated formula'
g++ -std=c++20 -O1 -fsanitize=undefined -fno-sanitize-recover=all -Ibuild bounds.cpp -o build/bounds
./build/bounds
