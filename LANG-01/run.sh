#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p build
g++ -std=c++20 -Wall -Wextra -O3 compiler.cpp -o build/aya
cd build
./aya < ../replay.aya
test "$(z3 check.smt2)" = unsat
echo "Z3 passed: formula and intermediate bounds"
g++ -std=c++20 -O3 -Wall -Wextra ../test.cpp -I. -o test
./test
mkdir -p negative
cd negative
sed 's/sub total/add total/' ../../replay.aya | ../aya
test "$(z3 check.smt2)" = sat
echo 'Z3 detected wrong formula'
printf 'let p = add n n\nreturn p\n' | ../aya && exit 1
printf 'let z = add h n\nreturn z\n' | ../aya && exit 1
echo 'Rebinding and type mismatch rejected'
