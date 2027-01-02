# sw: assembler, simulator and their tests

[Root README](../README.md) · [Start-here guide](../template/README.md) · [Software page](../docs/04_software.md) · [Instruction set](../docs/03_isa.md)

- The assembler turns a program into an image and refuses it if it can miss a deadline.
- The simulator (ISS) does exactly what the chip does in each clock. The RTL is compared with it.
- Both read their encodings from one file, so they cannot disagree with the RTL.
- Everything is plain Python and runs on a PC without the chip.
- `jspe_asm.py`, `jspe_iss.py` and `gen_isa.py` are frozen with the RTL.

## Files

| File | What it is | Why it exists / what it does |
|---|---|---|
| [jspe_asm.py](jspe_asm.py) | assembler | makes `.bin`, `.hex` and a listing from one or more `.s` files; computes the longest wait before each instruction and checks it against `.deadline` |
| [jspe_iss.py](jspe_iss.py) | simulator | the reference model: four engines, memory slots, pins, host link and Ethernet receiver, one step per clock |
| [jspe_lint.py](jspe_lint.py) | check inside the simulator | reports a program that reads a register nobody has written; the chip does not reset those |
| [gen_isa.py](gen_isa.py) | generator | makes the tables below from [isa.yaml](../docs/spec/isa.yaml); `--check` finds old ones |
| [isa_def.py](isa_def.py) | generated tables | encodings for the assembler and the simulator; do not edit |
| [pio_emu.py](pio_emu.py) | model of the RP2350's programmable IO | lets the tests run the fast host link clock by clock |
| [tests/](tests) | tests of all of this and of every program | see below |
| [indep/](indep/) | second model of the chip, with a differential test | written from the documents alone; compares every output pad with the simulator in every clock |
| [trial/draw.py](trial/draw.py) | the draw of the flexibility trial | picks five protocols from a public random number, so nobody can choose |
| [trial/new_protocol.py](trial/new_protocol.py) | start of a new protocol | makes program, design note and tests from the template |
| [trial/template/](trial/template) | the template | a working UART stub: `prog.s`, `design.md`, tests for simulator and RTL, a reference decoder |

## Tests

`make swtest` runs them without the slow ones, `make swtest-all` runs all. One file: `python -m pytest -q sw/tests/test_uart.py`.

| Group | Files in `tests/` | What they check |
|---|---|---|
| Assembler and timing | `test_toolchain`, `test_timing`, `test_bounds`, `test_sweep`, `test_sweep_trial`, `test_first`, `test_header_words` | encodings, errors, fetch timing; the timing bound is never too short |
| Simulator | `test_iss`, `test_blocks`, `test_feed`, `test_lint`, `test_lint_gaps`, `test_backlog` | each instruction and unit; reads of unset state |
| Host side | `test_hostlink`, `test_host_link`, `test_uart_link`, `test_pio_link`, `test_link_noise`, `test_host_examples`, `test_demo_board` | loading, reloading, flow control, lost and doubled bytes; the board scripts on a fake RP2350 |
| UART, SPI, I2C | `test_uart*`, `test_spi*`, `test_i2c*`, `test_variants`, `test_modes_cover` | all modes, rates and limits, against models of the partner |
| CAN and USB | `test_can*`, `test_usb*`, `test_f11_can` | arbitration, errors, enumeration, slow edges |
| Ethernet | `test_eth*`, `test_lp`, `test_mdio`, `test_crc32`, `test_f12_eth` | frames, link pulses, the receiver with noise, ARP and ping |
| Debug and PS/2 | `test_jtag`, `test_swd`, `test_swo`, `test_ps2` | both sides of each bus |
| Sensors, lamps, audio, industry | `test_extras_*`, `test_f11_*`, `test_f12_*`, `test_notdesigned` | one file per protocol group |
| Bridges, monitors, meters, faults | `test_bridge`, `test_*_mon`, `test_mon1`, `test_monitor_host`, `test_measure*`, `test_faults`, `test_ei1` | uses that need no second chip |
| Several at once | `test_concurrent`, `test_scenario`, `test_usecases`, `test_hotswap` | programs side by side; loading a new one without a power cycle, or while others run |
| Random and margin | `test_rnd`, `test_margin` | random data, rate and errors; how far a clock may be off |
| Trial | `test_trial_*` | the five drawn protocols, the draw and the template |
| Documents | `test_doc_lint`, `test_prompt_list` | the scripts that check and write the pages |

| Helper | Files in `tests/` | What it does |
|---|---|---|
| Harness | `harness.py`, `conftest.py` | assembles, loads, drives pads, measures delays |
| Coverage | `iss_cover.py`, `test_cover.py` | which instruction cases the tests reach (`make cover-iss`); the cases that no program reaches |
| Models of partners | `models.py`, `spi_models.py`, `*_models.py`, `trial_*_model.py`, `usb_host.py`, `eth_line.py`, `eth_rx_model.py` | written from the standards, without code from the simulator |
| Traffic | `*_sweep.py`, `eth_rx_stim.py`, `eth_probe_src.py` | input for the sweeps and the Ethernet tests |
| Second decoder | `trial_lpc_ref.py` | decoder for the one trial protocol sigrok cannot read |
| Fake board | `fake_rp2.py` | runs the board's code in CPython |
| MicroPython | `run_micropython.py`, `micropython/` | runs the board's code in the real interpreter, with stubs for the hardware; `make micropython` |

## Add a program

- Write it in [docs/spec/programs/](../docs/spec/programs/README.md) and state its limits with `.deadline`.
- Write the partner model from the standard, not from your program.
- The [guide](../template/README.md) shows every step.
