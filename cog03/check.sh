#!/usr/bin/env bash
# Usage from cog03: bash check.sh /path/to/adi-harness /path/to/cognitive-harness
# Set PYTHONPATH to the pinned Boros checkout. Use WITH_TORCH=1 for optional CPU checks.
set -euo pipefail
bin=$(realpath "$1")
src=$(realpath "$2")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sha256sum -c blind.sha256
python oracle/verify.py
cp -R field oracle "$tmp"
for domain in u v; do
    rm "$tmp/field/$domain/log.jsonl"
    (cd "$tmp/field/$domain" && python explore.py > "$tmp/$domain.log")
    cmp "$tmp/field/$domain/log.jsonl" "field/$domain/log.jsonl"
    cmp "$tmp/field/$domain/edges.json" "field/$domain/edges.json"
done
cp results.json "$tmp/expected.json"
python fit.py "$tmp/model" "$tmp/cog03_weights.hpp"
cmp "$tmp/cog03_weights.hpp" "$src/src/cog03_weights.hpp"
base64 -d model.bnet.b64 | cmp - "$tmp/model/fit/model.bnet"
python study.py "$bin" "$tmp/model"
cmp results.json "$tmp/expected.json"
python controls.py "$bin" | cmp - controls.json
python regression.py "$bin" | cmp - regression.json
python loss_test.py "$tmp/model" | cmp - loss_test.json
python torch_bridge.py --reference "$tmp/model/export.json"
if [[ ${WITH_TORCH:-0} == 1 ]]; then
    python torch_bridge.py "$tmp/model/export.json"
    python torch_train.py "$tmp/model"
fi
