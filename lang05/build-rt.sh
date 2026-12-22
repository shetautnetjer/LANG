#!/usr/bin/env bash
set -eu
root=${RATTLE_HOME:-/tmp/rattle}
libs=()
for c in core os access heap global alloc std; do libs+=("$c=$root/lib/$c.rti"); done
"$root/bin/rattle" build --unproved --crate-name oracle --output "$2" --library-crates core,os,access,heap,global,alloc,std "${libs[@]}" "oracle=$1,core,std"
