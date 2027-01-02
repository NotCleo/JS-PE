# Tester checklist

You check that the workspace of this repository works on your computer, by following the guide exactly as written. You need no knowledge of the chip.

Plan about ten minutes of typing and one to two and a half hours of waiting on 4 processors.

If a step does not work as written, stop and report it; do not repair it. The place where the guide is wrong is the result we need.

## 1. Pick your route

| You have | Follow |
|---|---|
| only a browser and a GitHub account | [13.1 GitHub Codespaces](README.md#131-github-codespaces) |
| Linux, or a Raspberry Pi 4 or 5 with a 64-bit system | [13.2 Docker on Linux](README.md#132-docker-on-linux) |
| a Mac | [13.3 Docker Desktop on macOS](README.md#133-docker-desktop-on-macos) |
| Windows 10 or 11 | [13.4 Docker Desktop on Windows](README.md#134-docker-desktop-on-windows) |
| VS Code and one of the above | [13.5 VS Code Dev Container](README.md#135-vs-code-dev-container) |
| Ubuntu 24.04, and you do not want Docker | [13.6 Native Ubuntu 24.04](README.md#136-native-ubuntu-2404) |

## 2. Do the steps

Copy each command from the guide and compare what you see with the line "Expected".

- [ ] Every installation step of your route ended without an error.
- [ ] `git clone` ended, and there is a folder `JS-PE`.
- [ ] `scripts/workspace_check.sh`, started with the command of your route, printed `PASS` in every row.
- [ ] Its last line starts with `all 14 checks passed`.
- [ ] The file `build/uart_echo.vcd` opens in a [waveform viewer](README.md#137-what-stays-on-your-own-machine) on your computer, and you see the signals below `tb`.

Then open a shell as your route shows (in Codespaces and VS Code: the TERMINAL panel) and run two commands of the guide:

- [ ] Section 2: `make check` ends with a line that contains `0 findings`.
- [ ] Section 3.2: the command that starts with `mkdir -p build && python3 sw/jspe_asm.py` reports 8 words, one engine, and its deadline ok.

## 3. Send this back

Copy it, fill it in, and open an [issue](https://github.com/NotCleo/JS-PE/issues/new) or send it to the person who asked you. Remove anything private from the output first.

```text
Route:            1.x
Computer:         (model or processor, memory)
System:           (name and version; on Linux and macOS also the output of: uname -m)
docker version:   (whole output; leave out for 1.1 and 1.6)
Steps that did not work as written:

Table (whole content of build/workspace_check.txt):

```
