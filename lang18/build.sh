#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.tools/lean-4.19.0-linux/bin:$PWD/.venv/bin:$PATH"
zdir=$(python3 -c 'import z3,pathlib;assert z3.get_version()[:3]==(4,13,3);print(pathlib.Path(z3.__file__).parent)')
mkdir -p lang18/build
g++ -O2 -std=c++20 -Wall -Wextra LANG-01/compiler.cpp -o lang18/build/aya
g++ -O2 -std=c++20 -Wall -Wextra -I"$zdir/include" lang18/solver.cpp -L"$zdir/lib" -Wl,-rpath,"$zdir/lib" -lz3 -o lang18/build/solver
