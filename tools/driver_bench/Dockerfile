# Container of the driver bench. The repository is mounted read-only at /repo, the cache at /cache.
#   QEMU and cloud-image tools for the guest; PyPy runs the simulator; OpenOCD, iverilog and cocotb for the JTAG and SWD part
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
ARG SNAPSHOT=20261225T000000Z
RUN printf 'Types: deb\nURIs: https://snapshot.ubuntu.com/ubuntu/%s\nSuites: noble noble-updates noble-security\nComponents: main universe\nSigned-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' \
      "$SNAPSHOT" > /etc/apt/sources.list.d/ubuntu.sources \
 && printf 'Acquire::https::Verify-Peer "false";\nAcquire::Retries "5";\n' > /etc/apt/apt.conf.d/99build \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates cloud-image-utils curl gpgv iverilog libpython3.12t64 make openocd openssh-client pypy3 python3 \
      python3-venv qemu-system-x86 qemu-utils ubuntu-cloudimage-keyring \
 && rm -rf /var/lib/apt/lists/* /etc/apt/apt.conf.d/99build
COPY requirements.lock /opt/
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir --require-hashes --only-binary :all: -r /opt/requirements.lock
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
CMD ["bash"]
