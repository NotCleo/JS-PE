# The tools of this repository, without the repository: mount or clone it into /work. Guide: template/README.md section 1
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09

# Ubuntu's archive as it was at this time: the exact versions below stay available there.
# The base image has no certificates yet, so Verify-Peer is off for this one step: the file 99build is removed in the same layer.
# apt still checks the signature of the package lists with the archive keyring, and the hash of every package.
ARG SNAPSHOT=20261225T000000Z
RUN printf 'Types: deb\nURIs: https://snapshot.ubuntu.com/ubuntu/%s\nSuites: noble noble-updates noble-security\nComponents: main universe\nSigned-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' \
      "$SNAPSHOT" > /etc/apt/sources.list.d/ubuntu.sources \
 && printf 'Acquire::https::Verify-Peer "false";\nAcquire::Retries "5";\n' > /etc/apt/apt.conf.d/99build \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      build-essential=12.10ubuntu1 \
      ca-certificates=20261130ubuntu0.24.04.1 \
      curl=8.5.0-2ubuntu10.17 \
      gh=2.45.0-1ubuntu0.3 \
      git=1:2.43.0-1ubuntu7.5 \
      iverilog=12.0-2build2 \
      libpython3.12t64=3.12.3-1ubuntu0.19 \
      make=4.3-4.1build2 \
      python3.12=3.12.3-1ubuntu0.19 \
      python3.12-dev=3.12.3-1ubuntu0.19 \
      python3.12-venv=3.12.3-1ubuntu0.19 \
      sigrok-cli=0.7.2-1build2 \
      verilator=5.020-1 \
      yosys=0.33-5build2 \
 && rm -rf /var/lib/apt/lists/* /etc/apt/apt.conf.d/99build

COPY tools/oss-cad-suite.lock tools/install_oss_cad.sh tools/fetch.sh /opt/cleo/
RUN /opt/cleo/install_oss_cad.sh /opt

# user cleo; any other user id (docker run --user) can write to the home folder and the Python environment too
RUN (userdel -r ubuntu 2>/dev/null || true) && useradd -m -u 1000 -s /bin/bash cleo && chmod 777 /home/cleo \
 && install -d -m 777 -o cleo -g cleo /work \
 && git config --system --add safe.directory '*' \
 && echo "PS1='cleo:\w\\$ '" >> /etc/bash.bashrc && rm -f /home/cleo/.bashrc

COPY requirements.lock tools/build.lock /opt/cleo/
RUN python3.12 -m venv /opt/cleo/venv \
 && /opt/cleo/venv/bin/pip install --no-cache-dir --require-hashes -r /opt/cleo/build.lock \
 && /opt/cleo/venv/bin/pip install --no-cache-dir --require-hashes --no-build-isolation -r /opt/cleo/requirements.lock \
 && chmod -R a+rwX /opt/cleo/venv

# CLEO_VENV: make accepts this environment in place of the clone's .venv
ENV CLEO_VENV=/opt/cleo/venv VIRTUAL_ENV=/opt/cleo/venv PATH=/opt/cleo/venv/bin:$PATH \
    OSS=/opt/oss-cad-suite/bin HOME=/home/cleo USER=cleo LANG=C.UTF-8
USER cleo
WORKDIR /work
CMD ["bash"]
