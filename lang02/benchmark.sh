#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash smoke.sh
# Seed the cache once. Uncached TLC measurements explicitly disable result caching.
python measure.py python tlc warm
python measure.py native
python summarize.py
