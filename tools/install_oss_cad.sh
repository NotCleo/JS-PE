#!/usr/bin/env bash
# Downloads the OSS CAD Suite of tools/oss-cad-suite.lock for this system, checks its SHA-256 and unpacks it.
# usage: tools/install_oss_cad.sh [folder], default ~/tools; the suite ends up in <folder>/oss-cad-suite
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
dest=${1:-$HOME/tools}
case "$(uname -m)" in x86_64) cpu=x64 ;; aarch64|arm64) cpu=arm64 ;; *) echo "no suite for $(uname -m)" >&2; exit 1 ;; esac
case "$(uname -s)" in Linux) os=linux ;; Darwin) os=darwin ;; *) echo "no suite for $(uname -s): use the container" >&2; exit 1 ;; esac
[ ! -e "$dest/oss-cad-suite" ] || { echo "$dest/oss-cad-suite exists: remove it first" >&2; exit 1; }
line=$(grep -v '^#' "$here/oss-cad-suite.lock" | grep -- "-$os-$cpu-")
file=${line##* } sum=${line%% *} day=${line##*-} day=${day%.tgz}
mkdir -p "$dest"
tmp=$dest/oss-cad-suite.new                        # on the same disk: 2.5 GB do not fit into every /tmp
"$here/fetch.sh" "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/${day:0:4}-${day:4:2}-${day:6:2}/$file" "$sum" "$dest/$file"
rm -rf "$tmp"; mkdir "$tmp"
echo "unpacking $file"
tar -xzf "$dest/$file" -C "$tmp"
mv "$tmp/oss-cad-suite" "$dest/oss-cad-suite"
rm -rf "$tmp" "${dest:?}/$file"
echo "OSS CAD Suite $(cat "$dest/oss-cad-suite/VERSION") in $dest/oss-cad-suite"
