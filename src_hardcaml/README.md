# Cleo RTL in Hardcaml

[Root README](../README.md) · [src/](../src) · [ARCHITECTURE](../docs/ARCHITECTURE.md)

A hand translation of the frozen RTL in [`src/`](../src) (tag `rtl-freeze`) into [Hardcaml](https://github.com/janestreet/hardcaml), one OCaml module per Verilog module, with the same ports, hierarchy and instance names.
It is a complementary deliverable: **the silicon is built from the Verilog in `src/`**, not from this folder.

## Status

- It builds (`dune build`), and the generator prints Verilog for the top and for every module. CI ([hardcaml.yaml](../.github/workflows/hardcaml.yaml)) does both, for the SRAM and the flop memory; green on `50c9b86` ([run 50610249968](https://github.com/NotCleo/JS-PE/actions/runs/50610249968)).
- It has **not been simulated**.
- It has **not been checked for equivalence** with `src/`.

## Install, build, generate

The toolchain is OCaml 5.3.0 with Hardcaml v0.17.1, in its own opam switch; the versions are pinned in [`opam`](opam).

```sh
opam switch create jspe-hardcaml ocaml-base-compiler.5.3.0 --no-switch
eval $(opam env --switch=jspe-hardcaml --set-switch)
cd src_hardcaml
opam install . --deps-only
dune build
dune exec bin/generate.exe                            # the top and everything below it, on stdout
dune exec bin/generate.exe -- jspe_link               # one module and its children
dune exec bin/generate.exe -- -o build all            # one file per module in build/
dune exec bin/generate.exe -- --mem flop -o build all # with the flop memory instead of the SRAM macro
```

`--list` prints the module names. The SRAM macro is a black box: it is instantiated but has no definition in the output.

## Modules

| Verilog (`src/`) | Hardcaml (`src_hardcaml/src/`) | Notes |
|---|---|---|
| `tt_um_notcleo_jspe.v` | `tt_um_notcleo_jspe.ml` | chip top, Tiny Tapeout pins; argument `mem` selects the memory |
| `jspe_alu.v` | `jspe_alu.ml` | |
| `jspe_arb.v` | `jspe_arb.ml` | |
| `jspe_engine.v` | `jspe_engine.ml` | |
| `jspe_epins.v` | `jspe_epins.ml` | `bnd` is two 12-bit registers, one per write enable |
| `jspe_eth_crc.v` | `jspe_eth_crc.ml` | |
| `jspe_eth_dpll.v` | `jspe_eth_dpll.ml` | combinational, signed arithmetic |
| `jspe_eth_rx.v` | `jspe_eth_rx.ml` | |
| `jspe_eth_smp.v` | `jspe_eth_smp.ml` | two flops on the falling clock edge |
| `jspe_feed.v` | `jspe_feed.ml` | |
| `jspe_fifo.v` | `jspe_fifo.ml` | functor over `W`; printed as `jspe_fifo` (8 bits) and `jspe_fifo_w9` |
| `jspe_lfsr.v` | `jspe_lfsr.ml` | `poly` is two 16-bit registers, one per write enable |
| `jspe_link.v` | `jspe_link.ml` | |
| `jspe_mem.v` | `jspe_mem.ml` | `Sram` (default) or `Flop`, in place of `JSPE_MEM_FLOP` |
| `jspe_pins.v` | `jspe_pins.ml` | |
| `jspe_seq.v` | `jspe_seq.ml` | |
| `jspe_shift.v` | `jspe_shift.ml` | |
| `jspe_sig.v` | `jspe_sig.ml` | |
| `jspe_timer.v` | `jspe_timer.ml` | |
| `RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v` | `RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml` | SRAM macro, an `Instantiation` with the same ports |
| `jspe_isa.vh` | `jspe_isa.ml` | encodings |
| | `jspe_util.ml` | helpers shared by the modules |

## What is expressed differently

- Resets are synchronous in `src/`, so they are `Reg_spec` clears (active low for `rst_n`, active high for an engine's `rst`). Registers without a reset in `src/` have none here.
- Ports named with an OCaml keyword have a trailing underscore in the record (`sig_`, `val_`) and the original name in the Verilog.
- Instances in the generate loop are named `g_eng_0_u_eng` instead of `g_eng[0].u_eng`.
- The `_unused` lint wires are left out.
- Hardcaml orders the ports of the printed modules itself (inputs, then outputs), so instantiate them by port name.
