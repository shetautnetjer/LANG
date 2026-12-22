set -eu
export PYTHONPATH="$1/toolz-0.12.1:$1/python-sortedcontainers-2.4.0:$1/cachetools-5.3.3/src:$PYTHONPATH"
python trial.py
python trial.py --reverse
