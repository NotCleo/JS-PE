FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

# same release and checksum as .github/actions/oss-cad/action.yml (D281, D456)
ARG OSS_TAG=2026-11-30
ARG OSS_SHA256=854854d1763bfb4bd3bb8af99b6a04c0e9df86cf83f9c66e2616337e6c3130f5

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl gh git jq make openocd python3 python3-venv sigrok-cli verilator \
    && rm -rf /var/lib/apt/lists/*

# $HOME/tools is the Makefile's default OSS path
RUN curl -fsSL --retry 5 --retry-delay 20 --retry-all-errors -o /tmp/oss.tgz \
      "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/${OSS_TAG}/oss-cad-suite-linux-x64-$(echo "${OSS_TAG}" | tr -d -).tgz" \
    && echo "${OSS_SHA256}  /tmp/oss.tgz" | sha256sum -c \
    && mkdir -p /home/vscode/tools && tar -xzf /tmp/oss.tgz -C /home/vscode/tools \
    && rm /tmp/oss.tgz && chown -R vscode:vscode /home/vscode/tools

# the suite's vvp wrapper swaps in its own Python and breaks cocotb: iverilog and vvp shims first (as the CI action and the
# Makefile's build/ivl), then the suite (yosys, sby, verilator, openocd); no apt iverilog or yosys to shadow them
RUN o=/home/vscode/tools/oss-cad-suite; d=/home/vscode/tools/ivl \
    && mkdir -p $d/lib && ln -sf $o/lib/libvvp.so.1 $d/lib/ \
    && printf '#!/bin/sh\nexec %s/bin/iverilog "$@"\n' $o > $d/iverilog \
    && printf '#!/bin/sh\nLD_LIBRARY_PATH=%s/lib exec %s/libexec/vvp "$@"\n' $d $o > $d/vvp \
    && chmod +x $d/iverilog $d/vvp && chown -R vscode:vscode $d
ENV PATH="/home/vscode/tools/ivl:/home/vscode/tools/oss-cad-suite/bin:${PATH}"
