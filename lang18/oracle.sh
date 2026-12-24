#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${RATTLE_ROOT:?set RATTLE_ROOT}" "${BAZEL:?set BAZEL}"
test "$(git -C "$RATTLE_ROOT" rev-parse HEAD)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  $RATTLE_ROOT/build/rattle" | sha256sum -c -
mkdir -p build/oracle/{third_party,src}
cp oracle.rt build/oracle/src/main.rt
cd build/oracle
if [[ ! -L third_party/rattle ]]; then ln -s "$RATTLE_ROOT" third_party/rattle; fi
test "$(realpath third_party/rattle)" = "$(realpath "$RATTLE_ROOT")"
cat >MODULE.bazel <<'EOF'
module(name="losscheck")
bazel_dep(name="rattle")
local_path_override(module_name="rattle",path="third_party/rattle")
EOF
cat >BUILD.bazel <<'EOF'
load("@rattle//bazel:rules.bzl", "rattle_binary")
rattle_binary(name="losscheck",deps=["@rattle//library/std"])
EOF
"$BAZEL" --ignore_all_rc_files --max_idle_secs=180 build --jobs=4 //:losscheck
cmp bazel-bin/losscheck bazel-bin/losscheck.verdict
test ! -e bazel-bin/losscheck.verdict.axioms
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
bazel-bin/losscheck > "$tmp"
diff -u <(printf '%s\n' 0 0 2 2 10 22 34 0 0 46 98 14) "$tmp"
echo "ORACLE=$PWD/bazel-bin/losscheck"
