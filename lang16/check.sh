set -eu
python temporal.py
python ../ade07/resume.py
../lang04/persistent fresh ../ade07/reopen.aya
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
sed 's/change \* -> current=0 checked=0 conflict=0 accepted=0/change * -> current=0/' ../ade07/reopen.aya > "$dir/bad.aya"
rc=0
../lang04/persistent fresh "$dir/bad.aya" || rc=$?
test "$rc" = 12
