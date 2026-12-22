#!/usr/bin/env bash
# Run from cog04 using the four source and build paths described in README.md.
set -euo pipefail
if [[ $# -ne 4 ]]; then
    echo "usage: bash check.sh sdk03 sdk04 harness04 build04" >&2
    exit 2
fi
base=$(realpath "$1")
sdk=$(realpath "$2")
harness=$(realpath "$3")
build=$(realpath "$4")
export PYTHONPATH="$harness/tools:${PYTHONPATH:-}"
exe="$build/adi-harness"
cli="$build/adi_cog_sub/adi-cog"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ln -s "$sdk" "$tmp/sdk"
ln -s "$harness" "$tmp/harness"
here=$PWD
(cd "$tmp" && sha256sum -c "$here/native.sha256")
ctest --test-dir "$build" --output-on-failure --no-tests=error
python experiment.py freeze "$exe" "$base" "$tmp/models"
python research.py "$base" "$tmp/models" | cmp - calibration.json
python experiment.py audit "$exe" "$base" "$tmp/models" > "$tmp/audit.txt"
diff -rq models "$tmp/models"
python research.py "$base" models --final | cmp - research.json
cp data/delta.json "$tmp/cases.json"
base64 -d data/delta.gz.b64 | gzip -dc > "$tmp/receipts.json"
python prospective.py report "$base" "$tmp"|cmp - live.json
python controls.py "$base" "$tmp"|cmp - controls.json
base64 -d numerical/solver.json.gz.b64 | gzip -dc > "$tmp/solver.json"
python numerical/solver.py "$cli" | cmp - "$tmp/solver.json"
python numerical/route.py "$cli" | cmp - numerical/route.json
python numerical/cheap.py "$cli" | cmp - numerical/cheap.json
(cd ../cog03 && python regression.py "$exe" | cmp - regression.json && python controls.py "$exe" | cmp - controls.json)
echo "COG-04 replay passed"
