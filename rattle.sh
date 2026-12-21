#!/usr/bin/env bash
# Optional CPU integration. Run in an isolated x86-64 Linux environment.
set -euo pipefail
cd "$(dirname "$0")"
rev=3237c1496bb7566637d2bacf51c67d8c984d4e56
root=${RATTLE_SOURCE:-"$PWD/.tools/rattle-$rev"}
if [[ ! -d "$root" ]]; then
  mkdir -p .tools
  curl -fsSL --retry 2 "https://codeload.github.com/anthropics/rattle/tar.gz/$rev" -o .tools/rattle.tar.gz
  actual=$(gzip -dc .tools/rattle.tar.gz | { git get-tar-commit-id; cat >/dev/null; })
  [[ $actual == "$rev" ]]
  tar xzf .tools/rattle.tar.gz -C .tools
fi
cd "$root/rattle"
test -f bootstrap.sh
if [[ ! -x build/rattle ]]; then
  if [[ ${1:-} != --bootstrap ]]; then echo 'Compiler unavailable. On a 32 GiB Linux runner use bash rattle.sh --bootstrap.' >&2; exit 2; fi
  grep -qw avx2 /proc/cpuinfo
  for cmd in bazel rustup gcc cargo; do command -v "$cmd"; done
  bash bootstrap.sh
fi
bazel build --output_groups=code //library/{core,os,access,heap,global,alloc,std}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
{
  echo '#![dialect(Rust)]'
  sed '/^#\[total\]/d' "$OLDPWD/LANG-01/reference.rt"
  echo 'fn main() {'
  for pair in '0 0' '1 1' '5 11' '32767 0' '0 32767'; do
    read -r p n <<< "$pair"
    echo "assert!(expected_loss2($((2*p)), $((2*n)), false) == $((2*p)), \"false branch\");"
    echo "assert!(expected_loss2($((2*p)), $((2*n)), true) == $((2*n)), \"true branch\");"
  done
  echo '}'
} > "$work/main.rt"
libs=()
for c in core os access heap global alloc std; do libs+=("$c=bazel-bin/library/$c/$c.rti"); done
build/rattle build --unproved --crate-name oracle --output "$work/oracle" \
  --library-crates core,os,access,heap,global,alloc,std "${libs[@]}" "oracle=$work/main.rt,core,std"
"$work/oracle"
echo 'Rattle execution smoke test only. No proof checked.'
