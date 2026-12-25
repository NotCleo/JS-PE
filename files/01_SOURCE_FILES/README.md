# 01 RTL source

[Root README](../../README.md) · [files/](../README.md) · previous: [00_PDK](../00_PDK/README.md) · next: [02_RTL_LINT](../02_RTL_LINT/README.md)

What the chip is built from: the RTL, its source list and the specifications.

**Tool:** Verilog-2005 by hand; `sw/gen_isa.py` generates the ISA header

**Run:** `python3 sw/gen_isa.py --check` (under 1 s) checks that the generated files equal `isa.yaml`; it prints `67 instructions, 3416 undefined words, 0 errors`.

| file | what it is | in repo or link | size |
|---|---|---|---|
| `CORE/` | the Verilog modules | in repo: [CORE/README.md](CORE/README.md) | – |
| `INCLUDES/` | the generated ISA include file | in repo: [INCLUDES/README.md](INCLUDES/README.md) | – |
| `filelist.f` | source list of the GDS build (`source_files`) | in repo: [info.yaml](../../info.yaml) | 2.5 kB |
| `Makefile` | same source list for simulation (`PROJECT_SOURCES`) | in repo: [test/Makefile](../../test/Makefile) | 4.7 kB |
| `top.sv` | top module (Verilog-2005) | in repo: [src/tt_um_notcleo_jspe.v](../../src/tt_um_notcleo_jspe.v) | 8.9 kB |
| `requirements.md` | requirements | in repo: [docs/spec/requirements.md](../../docs/spec/requirements.md) | 12.8 kB |
| `arch.md` | architecture specification | in repo: [docs/spec/arch.md](../../docs/spec/arch.md) | 46.7 kB |
| `isa.md` | instruction set specification | in repo: [docs/spec/isa.md](../../docs/spec/isa.md) | 26.7 kB |
| `isa.yaml` | machine-readable instruction set | in repo: [docs/spec/isa.yaml](../../docs/spec/isa.yaml) | 20.2 kB |
| `pins.md` | pin assignment | in repo: [docs/spec/pins.md](../../docs/spec/pins.md) | 13.5 kB |
| `hostif.md` | host interface specification | in repo: [docs/spec/hostif.md](../../docs/spec/hostif.md) | 16.1 kB |
