#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
(cd ../lang04 && { test -x persistent || bash build.sh; })
python paths.py | diff - paths.json
python router.py | diff - routing.json
python replay_tests.py
(cd ../ade03 && python resume.py | diff - resume.json && python check.py | diff - gate.json)
