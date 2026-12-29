#!/usr/bin/env bash
# Driver bench, host side: only Docker is used here. Usage: run.sh build | fetch | provision | run <bench.py arguments>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
cache=${CLEO_BENCH_CACHE:-$(dirname "$repo")/driver-bench-cache}
image=cleo-driver-bench
mkdir -p "$cache/dl" "$cache/out"
kvm=()
if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then kvm=(--device /dev/kvm --group-add "$(stat -c %g /dev/kvm)"); fi

# waits while less than 2 GB of memory is available
room() {
  while [ "$(awk '/^MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)" -lt 2048 ]; do
    echo "less than 2 GB of memory available, waiting"; sleep 30
  done
}

# $1 = network: host only to download (nothing is configured), none for every run with drivers.
# A light job: 2 vCPUs and 2 GB for the guest, one process for the simulator, lowest priority (nice inside, too: the
# container is not a child of this shell)
box() {
  local net=$1; shift
  room
  trap 'docker stop -t 5 cleo-driver-bench > /dev/null 2>&1 || true' EXIT      # also when this script is stopped
  trap 'exit 130' INT TERM
  nice -n 10 docker run --rm --init --name cleo-driver-bench --network "$net" \
    --user "$(id -u):$(id -g)" "${kvm[@]}" --memory 3g --cpus 3 --cpu-shares 256 --cap-drop ALL \
    -v "$repo:/repo:ro" -v "$cache:/cache" -w /repo "$image" nice -n 10 "$@" &
  wait $!
}

case ${1:-} in
  build)     docker build --network host -t "$image" "$here" ;;
  fetch)     box host bash tools/driver_bench/fetch.sh ;;
  provision) box host python3 tools/driver_bench/bench.py provision ;;
  run)       shift; box none python3 tools/driver_bench/bench.py "$@" ;;
  *)         sed -n 2p "$0"; exit 2 ;;
esac
