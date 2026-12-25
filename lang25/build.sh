set -eu
g++ -std=c++20 -O3 -Wall -Wextra -Werror -I"$PTAH_PREFIX/include" lang25/driver.cpp "$PTAH_PREFIX/lib/libptah_core.a" -pthread -o "$OUT/driver25"
g++ -std=c++20 -O3 -Wall -Wextra -Werror -DLANG_COMPONENT_RECEIPTS -I"$HARNESS/include" -I"$SDK_PREFIX/include" lang21/consumer.cpp "$SDK_PREFIX/lib/libadi_cog_core.a" -pthread -o "$OUT/consumer25"
