#!/usr/bin/env bash
# Driver bench, host side: only Docker is used here.
#   run.sh build | fetch | provision      once: the container, the guest image, the guest's packages
#   run.sh vm [row, driver or bus ...]    I2C, SPI and USB rows in the guest     RUNS=2: how often each row runs
#   run.sh openocd [test ...]             JTAG and SWD rows on the RTL           J=6: simulations at a time
#   run.sh repro [i2c | usb | openocd]    the three findings without Cleo (repro/README.md)
#   run.sh report                         tables of ../../docs/11_driver_bench.md from the results
#   run.sh all | subset                   everything | one fault of each kind (the CI job)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
cache=${CLEO_BENCH_CACHE:-$(dirname "$repo")/driver-bench-cache}
image=cleo-driver-bench name=${CLEO_BENCH_NAME:-cleo-driver-bench}
lock=${CLEO_LOCK:-$cache/lock}
mkdir -p "$cache/dl" "$cache/out"
kvm=()
if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then kvm=(--device /dev/kvm --group-add "$(stat -c %g /dev/kvm)"); fi

# waits while less than 2 GB of memory is available
room() {
  while [ "$(awk '/^MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)" -lt 2048 ]; do
    echo "less than 2 GB of memory available, waiting"; sleep 30
  done
}

# $1 = network: host only to download (nothing is configured), none for every run with drivers; $2 = CPUs.
# Lowest priority inside too: the container is not a child of this shell
box() {
  local net=$1 cpus=$2; shift 2
  if docker container inspect "$name" > /dev/null 2>&1; then echo "a driver bench is running already ($name)" >&2; exit 1; fi
  room
  # shellcheck disable=SC2064  # the name as it is now
  trap "docker stop -t 5 $name > /dev/null 2>&1 || true" EXIT      # also when this script is stopped
  trap 'exit 130' INT TERM
  printf 'root:x:0:0::/:/bin/sh\nbench:x:%s:%s::/tmp:/bin/bash\n' "$(id -u)" "$(id -g)" > "$cache/passwd"    # ssh wants a name
  nice -n 10 docker run --rm --init --name "$name" --network "$net" \
    --user "$(id -u):$(id -g)" "${kvm[@]}" --memory 3g --cpus "$cpus" --cpu-shares 256 --cap-drop ALL \
    -e RUNS="${RUNS:-2}" -e HOLD="${HOLD:-0}" -e J="${J:-6}" -e EDGES="${EDGES:-0}" -v "$repo:/repo:ro" -v "$cache:/cache" -v "$cache/passwd:/etc/passwd:ro" \
    -w /repo "$image" nice -n 10 "$@" &
  wait $!
}

# the guest and the simulator are one light job (2 vCPUs, one process); the RTL part takes the lock CLEO_LOCK, for other heavy jobs to share
vm() { box none 3 pypy3 tools/driver_bench/bench.py matrix "$@"; }
rtl() { (name=$image-rtl; flock 9; box none "${J:-6}" bash tools/driver_bench/openocd.sh "$@") 9> "$lock"; }

repro() {
  name=$image-repro
  case ${1:-all} in all | openocd) box none 1 python3 tools/driver_bench/repro/swd_wait.py openocd 20 ;; esac
  case ${1:-all} in all) box none 3 python3 tools/driver_bench/bench.py repro ;; i2c | usb) box none 3 python3 tools/driver_bench/bench.py repro "$1" ;; esac
}

job=${1:-}; shift || true
case $job in
  build)     docker build --network host --build-arg SUITE="$(grep -- -linux-x64- "$here/../oss-cad-suite.lock")" -t "$image" "$here" ;;
  fetch)     box host 1 bash tools/driver_bench/fetch.sh ;;
  provision) box host 3 python3 tools/driver_bench/bench.py provision ;;
  vm)        vm "$@" ;;
  openocd)   rtl "$@" ;;
  repro)     repro "$@" ;;
  report)    python3 "$here/report.py" "$cache/out" "$@" ;;
  all)       vm; rtl; python3 "$here/report.py" "$cache/out" ;;
  subset)    export RUNS=1
             vm lm75/nack-ever at25/busy-write usbhid-keyboard/setcfg-ever; rtl swd_parity
             python3 "$here/report.py" "$cache/out" --check ;;
  *)         sed -n '3,8p' "$0"; exit 2 ;;
esac
