#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -sm) == 'Linux x86_64' ]]
for t in g++ python3 curl sha256sum zstd tar; do command -v "$t" >/dev/null; done
cache=${AYA_CACHE:-"$PWD/.cache"}
mkdir -p "$cache" .tools
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check --no-deps --find-links "$cache" --require-hashes -r requirements.txt
archive="$cache/lean.zst"
if [[ ! -x .tools/lean-4.19.0-linux/bin/lean ]]; then
  if [[ ! -f "$archive" ]]; then
    curl -fLsS --retry 2 https://github.com/leanprover/lean4/releases/download/v4.19.0/lean-4.19.0-linux.tar.zst -o "$archive.part"
    mv "$archive.part" "$archive"
  fi
  echo "6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe  $archive" | sha256sum -c -
  tar --zstd -xf "$archive" -C .tools
fi
