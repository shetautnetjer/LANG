#!/bin/bash
set -eu
cd "$(dirname "$0")"
g++ -std=c++20 -O2 -Wall -Wextra ../LANG-01/states.cpp -o states
python3 check.py
