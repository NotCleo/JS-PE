#!/usr/bin/env bash
# Downloads the OSS CAD Suite of tools/oss-cad-suite.lock for this CPU, checks its SHA-256 and unpacks it.
# usage: tools/install_oss_cad.sh [folder], default ~/tools; the suite ends up in <folder>/oss-cad-suite
set -euo pipefail
dest=${1:-$HOME/tools}
case "$(uname -m)" in x86_64) cpu=x64 ;; aarch64|arm64) cpu=arm64 ;; *) echo "no suite for $(uname -m)" >&2; exit 1 ;; esac
[ "$(uname -s)" = Linux ] || { echo "Linux only: use the container on $(uname -s)" >&2; exit 1; }
[ ! -e "$dest/oss-cad-suite" ] || { echo "$dest/oss-cad-suite exists: remove it first" >&2; exit 1; }
line=$(grep -v '^#' "$(dirname "$0")/oss-cad-suite.lock" | grep -- "-linux-$cpu-")
file=${line##* } day=${line##*-} day=${day%.tgz}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL --retry 5 --retry-delay 20 --retry-all-errors --connect-timeout 30 -o "$tmp/$file" \
  "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/${day:0:4}-${day:4:2}-${day:6:2}/$file"
(cd "$tmp" && echo "$line" | sha256sum -c)
mkdir -p "$dest"
tar -xzf "$tmp/$file" -C "$dest"
echo "OSS CAD Suite $(cat "$dest/oss-cad-suite/VERSION") in $dest/oss-cad-suite"
