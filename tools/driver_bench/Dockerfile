# Container of the driver bench. The repository is mounted read-only at /repo, the cache at /cache.
#   QEMU and cloud-image tools for the guest; PyPy runs the simulator; OpenOCD, iverilog and cocotb for the JTAG and SWD part
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
ARG SNAPSHOT=20261225T000000Z
# The base image has no CA certificates yet, so apt cannot check the server's (Verify-Peer) until ca-certificates is in.
# The packages are still checked: Signed-By names the archive's key, and the setting is removed in the same step
RUN printf 'Types: deb\nURIs: https://snapshot.ubuntu.com/ubuntu/%s\nSuites: noble noble-updates noble-security\nComponents: main universe\nSigned-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' \
      "$SNAPSHOT" > /etc/apt/sources.list.d/ubuntu.sources \
 && printf 'Acquire::https::Verify-Peer "false";\nAcquire::Retries "5";\n' > /etc/apt/apt.conf.d/99build \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates cloud-image-utils curl gpgv iverilog libpython3.12t64 make openssh-client pypy3 python3 \
      python3-venv qemu-system-x86 qemu-utils ubuntu-cloudimage-keyring \
 && rm -rf /var/lib/apt/lists/* /etc/apt/apt.conf.d/99build
COPY requirements.lock /opt/
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir --require-hashes --only-binary :all: -r /opt/requirements.lock
# OpenOCD of the OSS CAD Suite, as in the interop workflow: the 0.12.0 of Ubuntu has no SWD on its remote_bitbang adapter.
# SUITE is the line of ../oss-cad-suite.lock (run.sh passes it); only OpenOCD and the libraries it loads are kept
ARG SUITE
RUN set -eu; cd /tmp; f=${SUITE##* }; d=${f##*-}; d=${d%.tgz}; \
    curl -fsSL --retry 5 --retry-delay 20 --retry-all-errors -o "$f" \
      "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/$(echo "$d" | sed -E 's/(....)(..)(..)/\1-\2-\3/')/$f"; \
    echo "$SUITE" | sha256sum -c; \
    tar -xzf "$f" oss-cad-suite/lib oss-cad-suite/libexec/openocd oss-cad-suite/share/openocd; \
    mkdir -p /opt/openocd/lib; cd oss-cad-suite; \
    lib/ld-linux-x86-64.so.2 --inhibit-cache --library-path "$PWD/lib" --list libexec/openocd | \
      sed -nE 's/^[^/]*(\/[^ ]+) .*/\1/p' | xargs -I{} cp -L {} /opt/openocd/lib/; \
    cp -L lib/ld-linux-x86-64.so.2 /opt/openocd/lib/; cp libexec/openocd /opt/openocd/; cp -r share/openocd /opt/openocd/share; \
    printf '#!/bin/sh\nd=/opt/openocd\nexec $d/lib/ld-linux-x86-64.so.2 --inhibit-cache --library-path $d/lib $d/openocd -s $d/share/scripts "$@"\n' > /usr/local/bin/openocd; \
    chmod +x /usr/local/bin/openocd; rm -rf /tmp/*; openocd --version
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
CMD ["bash"]
