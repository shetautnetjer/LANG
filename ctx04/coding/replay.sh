#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for name in compiler delta cache boundary; do
  python "ctx04/coding/probes/$name.py" "$tmp/$name.json"
  cmp "$tmp/$name.json" "ctx04/coding/probes/$name.json"
done
