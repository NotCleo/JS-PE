#!/usr/bin/env bash
# Driver bench, host side: only Docker is used here. Usage: run.sh build | fetch | provision | run <bench.py arguments>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
cache=${CLEO_BENCH_CACHE:-$(dirname "$repo")/driver-bench-cache}
image=cleo-driver-bench
mkdir -p "$cache/dl" "$cache/out"
kvm=()
if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then kvm=(--device /dev/kvm --group-add "$(stat -c %g /dev/kvm)"); fi

# $1 = network: host only to download (nothing is configured), none for every run with drivers
box() {
  local net=$1; shift
  flock /tmp/cleo-heavy.lock nice -n 10 docker run --rm --init --name cleo-driver-bench --network "$net" \
    --user "$(id -u):$(id -g)" "${kvm[@]}" --memory 4g --cpus 4 --cpu-shares 256 --cap-drop ALL \
    -v "$repo:/repo:ro" -v "$cache:/cache" -w /repo "$image" "$@"
}

case ${1:-} in
  build)     docker build --network host -t "$image" "$here" ;;
  fetch)     box host bash tools/driver_bench/fetch.sh ;;
  provision) box host python3 tools/driver_bench/bench.py provision ;;
  run)       shift; box none python3 tools/driver_bench/bench.py "$@" ;;
  *)         sed -n 2p "$0"; exit 2 ;;
esac
