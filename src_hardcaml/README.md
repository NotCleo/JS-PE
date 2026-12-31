# Cleo RTL in Hardcaml

[Root README](../README.md) · [src/](../src) · [architecture](../docs/03_architecture.md)

- A hand translation of the frozen RTL in [`src/`](../src) (tag `rtl-freeze`) into [Hardcaml](https://github.com/janestreet/hardcaml), one OCaml module per Verilog module, with the same ports, hierarchy and instance names.
- It is a complementary deliverable: **the silicon is built from the Verilog in `src/`**, not from this folder.

## Status

All 19 modules are proven equivalent to `src/`, in the SRAM build and in the flop-memory build. Checked by [`scripts/hardcaml_equiv.sh`](../scripts/hardcaml_equiv.sh) with Yosys and ABC, in CI ([hardcaml.yaml](../.github/workflows/hardcaml.yaml), [CI run](https://github.com/NotCleo/JS-PE/actions/runs/52238839085)).

| Module | Register bits, paired one to one | Induction | Miter from zero | Result |
|---|---|---|---|---|
| `tt_um_notcleo_jspe` | 2 566 (SRAM), 4 619 (flop) | proven | proven | **equivalent** |
| `jspe_alu` | 48 | proven | proven | **equivalent** |
| `jspe_arb` | 2 | proven | proven | **equivalent** |
| `jspe_engine` | 378 | proven | proven | **equivalent** |
| `jspe_epins` | 42 | proven | proven | **equivalent** |
| `jspe_eth_crc` | 32 | proven | proven | **equivalent** |
| `jspe_eth_dpll` | 0 | proven | proven | **equivalent** |
| `jspe_eth_rx` | 193 | proven | proven | **equivalent** |
| `jspe_eth_smp` | 3 | proven | proven | **equivalent** |
| `jspe_feed` | 46 | proven | proven | **equivalent** |
| `jspe_fifo` | 36 (8 bits wide), 40 (9 bits wide) | proven | proven | **equivalent** |
| `jspe_lfsr` | 65 | proven | proven | **equivalent** |
| `jspe_link` | 235 | proven | proven | **equivalent** |
| `jspe_mem` | 0 (SRAM), 2 055 (flop) | proven | proven | **equivalent** |
| `jspe_pins` | 196 | proven | proven | **equivalent** |
| `jspe_seq` | 160 | proven | proven | **equivalent** |
| `jspe_shift` | 46 | proven | proven | **equivalent** |
| `jspe_sig` | 8 | proven | proven | **equivalent** |
| `jspe_timer` | 82 | proven | proven | **equivalent** |

- Register bits: every register bit in `src/` has one partner here, with the same name, clock and clock edge. `bnd`, `poly` and the pad configuration registers have other names here and are matched by a list in the script.
- Induction: Yosys `equiv_make`, `equiv_simple`, `equiv_induct`.
- From any state that is equal on both sides, all outputs and registers stay equal, with no limit in time. This covers the registers without a reset, as long as both sides power up alike.
- For the top, this step cuts out the blocks below it (compared at their ports, each proven in its own row).
- Miter from zero: both sides flat, the top with everything in it, all registers starting at 0, inputs and resets free.
- ABC `scorr` proves the outputs equal with no limit in time, so a bounded check (BMC) is only run for a counterexample when this proof fails.
- SRAM macro: a black box. All its inputs are compared; its read data is a free input shared by both sides.
- Constants: the 370 constants of [`jspe_isa.ml`](src/jspe_isa.ml) equal those of [`src/jspe_isa.vh`](../src/jspe_isa.vh), value and width.
- To test the check itself, CI plants one error in each block below the top, with three seeds, SRAM build: all 57 are found.
- Simulation: three system tests pass on the generated top (SRAM build) in the same bench as `src/`: `test_u3_u7_duplex` (UART), `test_sc1_ctrl_formats` (SPI), `test_ic1_ic3_ctrl` (I2C). The other system tests have not been run on it.
- In Hardcaml's own simulator the port equals our instruction-level simulator on five recorded system tests: see [below](#simulate-in-cyclesim).
- Not done: synthesis or layout of the generated Verilog.

## Install, build, generate

`./cleo.sh setup hardcaml` does this part for you, inside the repository; `./cleo.sh hardcaml` runs the proof. By hand: the toolchain is OCaml 5.3.0 with Hardcaml v0.17.1, in its own opam switch; the versions are pinned in [`jspe_hardcaml.opam`](jspe_hardcaml.opam).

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

The equivalence check runs from the repository root, in the same opam switch, with `yosys` and `yosys-abc` of the [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build) on `PATH`:

```sh
scripts/hardcaml_equiv.sh -j $(nproc)                 # every module, both memories, about 5 minutes
scripts/hardcaml_equiv.sh jspe_timer jspe_seq         # only these
scripts/hardcaml_equiv.sh -x 1 jspe_timer             # with one planted error, which must be found
```

- As an opam package: `opam install ./src_hardcaml` from the repository root installs the library `jspe_hardcaml` and the program `jspe_hardcaml_generate`, which takes the options of `bin/generate.exe`.
- `--list` prints the module names. Every module is printed once.
- The SRAM macro is a black box: it is instantiated but has no definition in the output.

## Simulate in Cyclesim

Cyclesim is the simulator inside Hardcaml. Here the port runs in it directly, without any Verilog. All 24 output pad bits (`uo_out`, `uio_out`, `uio_oe`) are compared in every clock with the ISS, our instruction-level simulator.

```sh
scripts/hardcaml_sim.sh -j 4                          # from the repository root, about 1 minute; or ./cleo.sh hardcaml-sim
```

1. Record: five system tests run unchanged on `src/`. For every clock, [cyclesim_rec.py](../test/cyclesim_rec.py) writes the inputs of the chip and the output pads of the ISS. The pads of the RTL are not recorded.
2. Replay: [lockstep.ml](sim/lockstep.ml) gives the inputs to the port, clock by clock, and compares its pads with the ISS.
3. Check of the check: two planted errors, a memory bit that always reads 0 and one wrong bit in the recording. Both must be found.

| Test | What runs | Clocks compared | Mismatches |
|---|---|---|---|
| `test_scenario_rtl` | UART, both directions at once ([uart_echo.yaml](../scenarios/uart_echo.yaml)) | 15 079 | 0 |
| `test_sc1_ctrl_formats` | SPI controller, eight formats, and a chip reset in the middle of a transfer | 125 116 | 0 |
| `test_a1_sensor_stretches_one_read` | I2C sensor that stretches one read | 116 431 | 0 |
| `test_joybus_console_session` | [Joybus demo](../docs/10_demo_new_protocol.md): a console asks five times | 105 289 | 0 |
| `test_joybus_bad_frames` | Joybus demo: broken frames | 87 441 | 0 |

- Loading the program over the host link is part of every test.
- Memory: Cyclesim refuses the black box of the SRAM macro. The build in `sim/` compiles the files of `src/` unchanged and replaces only the macro, by a [512 x 16 RAM model](sim/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml). The flop memory would run too, but it has 128 words and the chip has 512.
- Ethernet receiver: left out. Its sampler uses the falling clock edge, and Cyclesim updates every register once per clock and ignores the edge. The receiver is in the simulated circuit, but it is off in all five tests (the recorder checks that), so this simulation says nothing about it.
- Not compared: the 12 to 20 clocks of each test in which the chip is in reset, which the ISS does not model.
- CI: job `cyclesim` of the [hardcaml workflow](../.github/workflows/hardcaml.yaml).

## Modules

| Verilog (`src/`) | Hardcaml (`src_hardcaml/src/`) | Notes |
|---|---|---|
| `tt_um_notcleo_jspe.v` | [tt_um_notcleo_jspe.ml](src/tt_um_notcleo_jspe.ml) | chip top, Tiny Tapeout pins; argument `mem` selects the memory |
| `jspe_alu.v` | [jspe_alu.ml](src/jspe_alu.ml) | |
| `jspe_arb.v` | [jspe_arb.ml](src/jspe_arb.ml) | |
| `jspe_engine.v` | [jspe_engine.ml](src/jspe_engine.ml) | |
| `jspe_epins.v` | [jspe_epins.ml](src/jspe_epins.ml) | `bnd` is two 12-bit registers, one per write enable |
| `jspe_eth_crc.v` | [jspe_eth_crc.ml](src/jspe_eth_crc.ml) | |
| `jspe_eth_dpll.v` | [jspe_eth_dpll.ml](src/jspe_eth_dpll.ml) | combinational, signed arithmetic |
| `jspe_eth_rx.v` | [jspe_eth_rx.ml](src/jspe_eth_rx.ml) | |
| `jspe_eth_smp.v` | [jspe_eth_smp.ml](src/jspe_eth_smp.ml) | two flops on the falling clock edge |
| `jspe_feed.v` | [jspe_feed.ml](src/jspe_feed.ml) | |
| `jspe_fifo.v` | [jspe_fifo.ml](src/jspe_fifo.ml) | functor over `W`; printed as `jspe_fifo` (8 bits) and `jspe_fifo_w9` |
| `jspe_lfsr.v` | [jspe_lfsr.ml](src/jspe_lfsr.ml) | `poly` is two 16-bit registers, one per write enable |
| `jspe_link.v` | [jspe_link.ml](src/jspe_link.ml) | |
| `jspe_mem.v` | [jspe_mem.ml](src/jspe_mem.ml) | `Sram` (default) or `Flop`, in place of `JSPE_MEM_FLOP` |
| `jspe_pins.v` | [jspe_pins.ml](src/jspe_pins.ml) | |
| `jspe_seq.v` | [jspe_seq.ml](src/jspe_seq.ml) | |
| `jspe_shift.v` | [jspe_shift.ml](src/jspe_shift.ml) | |
| `jspe_sig.v` | [jspe_sig.ml](src/jspe_sig.ml) | |
| `jspe_timer.v` | [jspe_timer.ml](src/jspe_timer.ml) | |
| `RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v` | [RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml](src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml) | SRAM macro, an `Instantiation` with the same ports |
| `jspe_isa.vh` | [jspe_isa.ml](src/jspe_isa.ml) | encodings |
| | [jspe_util.ml](src/jspe_util.ml) | helpers shared by the modules |

Other files:

| File | What it is |
|---|---|
| [bin/generate.ml](bin/generate.ml) | prints the Verilog of one module or of all; options `--mem` and `-o` |
| [sim/lockstep.ml](sim/lockstep.ml) | runs the port in Cyclesim on a recording and compares the pads; option `--plant` |
| [sim/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml](sim/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml) | the SRAM macro with a body, for the simulation only |
| [dune-project](dune-project), [bin/dune](bin/dune), [src/dune](src/dune), [sim/dune](sim/dune) | build files of dune |
| [jspe_hardcaml.opam](jspe_hardcaml.opam) | the opam package: its dependencies with their versions, and how to build it |
| [.gitignore](.gitignore) | keeps the build output out of git |

## What is expressed differently

- Resets are synchronous in `src/`, so they are `Reg_spec` clears (active low for `rst_n`, active high for an engine's `rst`). Registers without a reset in `src/` have none here.
- Ports named with an OCaml keyword have a trailing underscore in the record (`sig_`, `val_`) and the original name in the Verilog.
- Instances in the generate loop are named `g_eng_0_u_eng` instead of `g_eng[0].u_eng`.
- The `_unused` lint wires are left out.
- Hardcaml orders the ports of the printed modules itself (inputs, then outputs), so instantiate them by port name.
