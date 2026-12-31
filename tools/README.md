# tools: fixed versions of the build tools

[Root README](../README.md) · [Start-here guide](../template/README.md)

- These files make a build repeatable: each fixes a version and its checksum.
- The OSS CAD Suite holds Yosys, SymbiYosys, Verilator and Icarus. The proofs and gate-level runs need it.
- CI, the container and a local install use the same release.
- `./cleo.sh setup` uses these files; you need not call them yourself. With the [container](../template/README.md) you need nothing from this folder.
- The Python packages of the project are in [requirements.txt](../requirements.txt), not here.

| File | What it is | Why it exists / what it does |
|---|---|---|
| [setup.conf](setup.conf) | versions, addresses and package names per system | The only list that `./cleo.sh setup` installs from. |
| [fetch.sh](fetch.sh) | download of one file | Goes on with a part of an earlier try and checks the SHA-256. |
| [oss-cad-suite.lock](oss-cad-suite.lock) | the release of 2026-11-30 for Linux and macOS, x64 and arm64, with SHA-256 | The newest release can change a result overnight, and asking for it failed in CI ([B93](../docs/19_bugs.md#b93)). |
| [install_oss_cad.sh](install_oss_cad.sh) | installer for Linux and macOS | Picks the file for your CPU, downloads it, checks the SHA-256 and unpacks it. It stops if the folder exists. |
| [build.lock](build.lock) | `setuptools` and `wheel` with hashes | cocotb has no ready package for ARM64 and is built there. These two do the build. |
| [driver_bench/](driver_bench/README.md) | stock Linux drivers and OpenOCD against a simulated Cleo with faults | Shows what real drivers do when a device misbehaves ([results](../docs/09_driver_bench.md)). |

```sh
tools/install_oss_cad.sh          # into ~/tools/oss-cad-suite
tools/install_oss_cad.sh /opt     # into /opt/oss-cad-suite
```

To move to another release, change the lock file and the version in [the CI action](../.github/actions/oss-cad/action.yml) together.
