FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

# same release and checksum as .github/workflows/verify.yaml (D281)
ARG OSS_TAG=2026-11-30
ARG OSS_SHA256=854854d1763bfb4bd3bb8af99b6a04c0e9df86cf83f9c66e2616337e6c3130f5

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl gh git iverilog jq make python3 python3-venv sigrok-cli verilator \
    && rm -rf /var/lib/apt/lists/*

# $HOME/tools is the Makefile's default OSS path
RUN curl -fsSL --retry 5 --retry-delay 20 --retry-all-errors -o /tmp/oss.tgz \
      "https://github.com/YosysHQ/oss-cad-suite-build/releases/download/${OSS_TAG}/oss-cad-suite-linux-x64-$(echo "${OSS_TAG}" | tr -d -).tgz" \
    && echo "${OSS_SHA256}  /tmp/oss.tgz" | sha256sum -c \
    && mkdir -p /home/vscode/tools && tar -xzf /tmp/oss.tgz -C /home/vscode/tools \
    && rm /tmp/oss.tgz && chown -R vscode:vscode /home/vscode/tools

# appended, not prepended: simulations use the system iverilog and verilator, yosys and sby come from the suite
ENV PATH="${PATH}:/home/vscode/tools/oss-cad-suite/bin"
