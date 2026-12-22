set -eu
dest=$(mktemp -d)
trap 'rm -rf "$dest"' EXIT
for source in more-itertools/more-itertools/v10.5.0 more-itertools/more-itertools/v10.6.0 pypa/packaging/24.1 pypa/packaging/24.2 pallets/click/8.1.8 pallets/click/8.1.7; do
  curl -fsSL "https://codeload.github.com/${source%/*}/tar.gz/${source##*/}" -o "$dest/source.tgz"
  tar xzf "$dest/source.tgz" -C "$dest"
done
python collect.py "$dest"
