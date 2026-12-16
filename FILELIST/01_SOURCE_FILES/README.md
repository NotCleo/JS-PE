# 01 RTL source

**Tool:** Verilog-2005 by hand; `sw/gen_isa.py` generates the ISA header

## Inputs

- Specs in `docs/spec/` (requirements, architecture, ISA, pins, host interface)
- `docs/spec/isa.yaml`, the machine-readable instruction set

## Outputs

- Verilog in `src/`, frozen at tag rtl-freeze (2387fee)

## Template files

| Template file | Here |
|---|---|
| `filelist.f` | [info.yaml](../../info.yaml) (`source_files`); the same list is `PROJECT_SOURCES` in [test/Makefile](../../test/Makefile) |
| `top.sv` | [src/tt_um_notcleo_jspe.v](../../src/tt_um_notcleo_jspe.v) (Verilog-2005) |

## Subfolders

- [CORE](CORE/README.md)
- [INCLUDES](INCLUDES/README.md)

## Files in the repository

- [info.yaml](../../info.yaml)
- [sw/gen_isa.py](../../sw/gen_isa.py)
- [docs/spec/isa.yaml](../../docs/spec/isa.yaml)
- [docs/spec/REQUIREMENTS.md](../../docs/spec/REQUIREMENTS.md)
- [docs/spec/ARCH.md](../../docs/spec/ARCH.md)
- [docs/spec/ISA.md](../../docs/spec/ISA.md)
- [docs/spec/PINS.md](../../docs/spec/PINS.md)
- [docs/spec/HOSTIF.md](../../docs/spec/HOSTIF.md)

## Not copied (GitHub deletes artifacts about 90 days after the run)

- CI artifact: [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) / `tt_submission/src/tt_um_notcleo_jspe.v` (8.9 kB)

## Notes

- The run's `src/` copy (in `tt_submission` and `precheck_reports` paths) is what was hardened.
