#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
(cd ../lang04 && bash build.sh)
python collect.py | diff - observations.json
python grade.py | diff - results.json
