# 01 RTL source

[Root README](../../README.md) · [files/](../README.md) · previous: [00_PDK](../00_PDK/README.md) · next: [02_RTL_LINT](../02_RTL_LINT/README.md)

- What the chip is built from: the RTL, its source list and the specifications.
- Tool: written by hand; `sw/gen_isa.py` generates the instruction header.
- Run: `python3 sw/gen_isa.py --check` ends with `67 instructions, 3416 undefined words, 0 errors`.

| File | What it is | Where | Size |
|---|---|---|---|
| [CORE/](CORE/README.md) | the Verilog modules | here |  |
| [INCLUDES/](INCLUDES/README.md) | the generated ISA include file | here |  |
| [filelist.f](../../info.yaml) | source list of the GDS build (`source_files`) | repository | 2.5 kB |
| [Makefile](../../test/Makefile) | same source list for simulation (`PROJECT_SOURCES`) | repository | 4.7 kB |
| [top.sv](../../src/tt_um_notcleo_jspe.v) | top module (Verilog-2005) | repository | 8.9 kB |
| [requirements.md](../../docs/spec/requirements.md) | requirements | repository | 12.8 kB |
| [arch.md](../../docs/spec/arch.md) | architecture specification | repository | 46.7 kB |
| [isa.md](../../docs/spec/isa.md) | instruction set specification | repository | 26.7 kB |
| [isa.yaml](../../docs/spec/isa.yaml) | machine-readable instruction set | repository | 20.2 kB |
| [pins.md](../../docs/spec/pins.md) | pin assignment | repository | 13.5 kB |
| [hostif.md](../../docs/spec/hostif.md) | host interface specification | repository | 16.1 kB |
