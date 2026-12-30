#!/usr/bin/env bash
# Finding 3 before and after OpenOCD's own fix: builds the fixing commit and its parent in a throw-away container and runs
# swd_wait.py on both. usage: openocd_fix.sh          needs Docker and the network, about 3 minutes
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
nice -n 10 docker run --rm --name cleo-driver-bench-fix --cpus 6 --memory 3g -v "$here:/r:ro" \
  ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 bash -c '
set -e; export DEBIAN_FRONTEND=noninteractive
{ apt-get update; apt-get install -y --no-install-recommends autoconf automake ca-certificates gcc git libc6-dev libtool make pkg-config python3 texinfo; } > /tmp/apt.log 2>&1 || { tail /tmp/apt.log; exit 1; }
git clone -q --filter=blob:none https://github.com/openocd-org/openocd /o; cd /o
for c in 31af18e9d1807d442885d0254ff5b13a66ea3a65~1 31af18e9d1807d442885d0254ff5b13a66ea3a65; do
  git checkout -q "$c"; git submodule update -q --init jimtcl; rm -rf /b; mkdir /b
  { ./bootstrap nosubmodule; cd /b; /o/configure --disable-werror --enable-internal-jimtcl --enable-remote-bitbang --disable-doxygen-html; make -j6; } > /tmp/build.log 2>&1 || { tail -20 /tmp/build.log; exit 1; }
  echo "== $(git -C /o log -1 --format="%h %cs %s")"; python3 /r/swd_wait.py /b/src/openocd 10; cd /o
done'
