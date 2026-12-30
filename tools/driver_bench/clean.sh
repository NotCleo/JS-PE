#!/usr/bin/env bash
# Removes everything the driver bench made: its containers, its image and its cache folder
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd)
cache=${CLEO_BENCH_CACHE:-$(dirname "$repo")/driver-bench-cache}
docker rm -f cleo-driver-bench cleo-driver-bench-rtl cleo-driver-bench-repro 2>/dev/null || true
docker image rm cleo-driver-bench 2>/dev/null || true
if [ -d "$cache/dl" ] && [ -d "$cache/out" ]; then rm -rf -- "$cache"; echo "removed $cache"; fi
