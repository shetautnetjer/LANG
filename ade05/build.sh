#!/bin/bash
set -eu
# Source roots for cognitive-sdk and cognitive-harness. Build outside repo.
sdk=$(realpath "$1")
harness=$(realpath "$2")
mkdir -p "$3"
out=$(realpath "$3")
cd "$out"
flags=(-std=c++20 -Wall -Wextra -Werror -Wpedantic -I"$sdk/include" -I"$harness/include")
g++ "${flags[@]}" -c "$sdk"/src/{sha256,json,operators,sim_env,math_faculties}.cpp
ar rcs sdk.a {sha256,json,operators,sim_env,math_faculties}.o
g++ "${flags[@]}" "$sdk/tests/test_adi_cog.cpp" sdk.a -o test_sdk
./test_sdk
g++ "${flags[@]}" -c "$harness"/src/{stimulus,state,context,authority,provider,identity,acp_client,harness}.cpp
ar rcs harness.a {stimulus,state,context,authority,provider,identity,acp_client,harness}.o
g++ "${flags[@]}" "$harness/src/adi_harness_cli.cpp" harness.a sdk.a -o adi-harness
./adi-harness self-test
