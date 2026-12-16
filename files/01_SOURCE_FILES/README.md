# 01 RTL source

What the chip is built from: the RTL, its source list and the specifications.

**Tool:** Verilog-2005 by hand; `sw/gen_isa.py` generates the ISA header

| file | what it is | in repo or link | size |
|---|---|---|---|
| `CORE/` | the Verilog modules | in repo: [CORE/README.md](CORE/README.md) | – |
| `INCLUDES/` | the generated ISA include file | in repo: [INCLUDES/README.md](INCLUDES/README.md) | – |
| `filelist.f` | source list of the GDS build (`source_files`) | in repo: [info.yaml](../../info.yaml) | 2.5 kB |
| `Makefile` | same source list for simulation (`PROJECT_SOURCES`) | in repo: [test/Makefile](../../test/Makefile) | 4.5 kB |
| `top.sv` | top module (Verilog-2005) | in repo: [src/tt_um_notcleo_jspe.v](../../src/tt_um_notcleo_jspe.v) | 8.9 kB |
| `REQUIREMENTS.md` | requirements | in repo: [docs/spec/REQUIREMENTS.md](../../docs/spec/REQUIREMENTS.md) | 12.8 kB |
| `ARCH.md` | architecture specification | in repo: [docs/spec/ARCH.md](../../docs/spec/ARCH.md) | 46.7 kB |
| `ISA.md` | instruction set specification | in repo: [docs/spec/ISA.md](../../docs/spec/ISA.md) | 26.7 kB |
| `isa.yaml` | machine-readable instruction set | in repo: [docs/spec/isa.yaml](../../docs/spec/isa.yaml) | 20.2 kB |
| `PINS.md` | pin assignment | in repo: [docs/spec/PINS.md](../../docs/spec/PINS.md) | 13.4 kB |
| `HOSTIF.md` | host interface specification | in repo: [docs/spec/HOSTIF.md](../../docs/spec/HOSTIF.md) | 16.1 kB |
