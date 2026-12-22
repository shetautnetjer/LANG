set -eu
python study17.py
python study17.py --masked
python ../ade08/refresh.py
../lang04/persistent fresh dependency.aya
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed 's/reads=1 pending=0/reads=0 pending=0/' dependency.aya > "$tmp/frozen.aya"
rc=0
../lang04/persistent fresh "$tmp/frozen.aya" || rc=$?
test "$rc" = 12
