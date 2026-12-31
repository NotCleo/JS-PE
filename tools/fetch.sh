#!/usr/bin/env bash
# Downloads one file and checks its SHA-256. A part of an earlier try is continued.
# usage: tools/fetch.sh <address> <sha256> <file>      CLEO_DOWNLOADS=<folder>: take the file from there if it is in it
set -euo pipefail
url=$1 sum=$2 out=$3 name=$(basename "$3")
sha() { if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
if [ -f "${CLEO_DOWNLOADS:-/nonexistent}/$name" ]; then
  echo "$name: from $CLEO_DOWNLOADS"
  cp "$CLEO_DOWNLOADS/$name" "$out"
elif [ ! -f "$out" ]; then
  echo "$name: from $url"
  part=$out.part
  curl -fsSL --retry 5 --retry-delay 10 --connect-timeout 30 --speed-limit 1000 --speed-time 60 -C - -o "$part" "$url" &
  pid=$!
  trap 'kill $pid 2> /dev/null || true' EXIT      # Ctrl-C leaves the part for the next try
  trap 'exit 130' INT; trap 'exit 143' TERM
  n=0
  while kill -0 $pid 2> /dev/null; do
    sleep 1; n=$((n + 1))
    if [ $((n % 15)) = 0 ] && [ -f "$part" ]; then echo "  $(($(wc -c < "$part") / 1048576)) MB"; fi
  done
  wait $pid || { rc=$?; echo "download failed (curl status $rc): $url" >&2; exit 1; }
  trap - EXIT
  mv "$part" "$out"
fi
have=$(sha "$out")
[ "$have" = "$sum" ] || { rm -f "$out"; echo "$name has the wrong SHA-256, removed: expected $sum, found $have" >&2; exit 1; }
