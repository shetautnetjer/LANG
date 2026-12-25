set -eu
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I"$PTAH_PREFIX/include" lang23/check.cpp "$PTAH_PREFIX/lib/libptah_core.a" -o "$OUT/goalcheck"
python3 lang23/probe.py "$OUT/goalcheck"
