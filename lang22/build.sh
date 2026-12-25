set -eu
g++ -std=c++20 -O3 -Wall -Wextra -Werror -I"$PTAH_PREFIX/include" lang22/restart.cpp "$PTAH_PREFIX/lib/libptah_core.a" -pthread -o "$OUT/restart"
