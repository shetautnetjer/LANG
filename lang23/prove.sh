set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
test "$(git -C "$RATTLE_ROOT" rev-parse HEAD)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  $RATTLE_ROOT/build/rattle" | sha256sum -c -
mkdir "$1"
cd "$1"
mkdir src proofs
ln -s "$RATTLE_ROOT" rattle
cp "$here/gate.rt" src/main.rt
printf '%s\n' 'pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic' > proofs/Lib.antt
cat > MODULE.bazel <<'EOF'
module(name="goalcheck")
bazel_dep(name="rattle")
local_path_override(module_name="rattle",path="rattle")
EOF
cat > BUILD.bazel <<'EOF'
load("@rattle//bazel:rules.bzl","rattle_binary")
rattle_binary(name="gate",deps=["@rattle//library/std"],proved=True)
EOF
if [[ "$2" == paired ]]; then
  sed -i -e 's/eqb goal 1/eqb artifact 1/' -e 's/(goal == 1)/(artifact == 1)/' src/main.rt
elif [[ "$2" == broken ]]; then
  sed -i 's/(goal == 1)/(artifact == 1)/' src/main.rt
else
  test "$2" = original
fi
"$BAZEL" --ignore_all_rc_files --max_idle_secs=180 build --jobs=4 --repository_disable_download //:gate
cmp bazel-bin/gate bazel-bin/gate.verdict
test ! -e bazel-bin/gate.verdict.axioms
sha256sum src/main.rt bazel-bin/gate bazel-bin/gate.verdict
