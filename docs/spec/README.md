# docs/spec: the specification and the design notes

[Root README](../../README.md) · [All docs](../README.md) · [Decision log](../22_decisions.md)

- These pages were written before the code. A change of the chip starts here, then goes to the RTL and the tools.
- Reading order: requirements, arch, isa, pins, hostif, verif_plan.
- The pages in [docs/](../README.md) explain; the pages here define. If they differ, these are right.
- `isa.yaml` is read by a generator, so the assembler, the simulator and the RTL cannot disagree on an encoding.
- Design notes describe one feature and its plan. They keep the plan's words, also where the result came out different.

## The specification

| File | What it specifies | RTL and tools that follow it |
|---|---|---|
| [requirements.md](requirements.md) | the brief in our words: pins, clock, area, protocols; MUST, SHOULD, STRETCH | everything; checked by the plan below |
| [arch.md](arch.md) | blocks and ports, memory slots, fetch, clock rules, reset | every file in [src/](../../src), [sw/jspe_iss.py](../../sw/jspe_iss.py) |
| [isa.md](isa.md) | what each instruction, guard and register does, assembler syntax, timing bound | `jspe_seq`, `jspe_alu`, `jspe_shift`, `jspe_timer`, `jspe_epins`; assembler and simulator |
| [isa.yaml](isa.yaml) | the same encodings for machines | [sw/gen_isa.py](../../sw/gen_isa.py) makes `sw/isa_def.py`, `src/jspe_isa.vh` and `formal/jspe_fv_isa.vh` |
| [pins.md](pins.md) | the pads, the board's GPIO numbers, default pins per protocol | `jspe_pins`, `info.yaml`, the host examples |
| [hostif.md](hostif.md) | the host link: frames, commands, registers, flow control, image format | `jspe_link`, [host/jspe.py](../../host/jspe.py), assembler output `.bin` |
| [memmap.md](memmap.md) | who owns which words of the shared memory | `programs/cleo_mem.inc`; the assembler refuses overlaps |
| [eth_rx.md](eth_rx.md) | the Ethernet receiver: decoder, ring of slots, registers | `jspe_eth_rx`, `_dpll`, `_crc`, `_smp`; the receiver of the simulator |
| [verif_plan.md](verif_plan.md) | what is tested, against what, with which tool, when it counts as done | [sw/tests/](../../sw/tests), [test/](../../test/README.md), [formal/](../../formal/README.md) |
| [protocol_tests.yaml](protocol_tests.yaml) | the tests of each finished protocol mode | read by `scripts/doc_lint.py`, counted in [verification 10](../10_verification.md#10-coverage) |
| [programs/](programs/README.md) | the 112 protocol programs, their sizes and design notes | assembled for the chip; run by every test |

## Design notes

| File | What it plans | What came of it |
|---|---|---|
| [websim_design.md](websim_design.md) | the chip in the browser: parts, rules, steps, what was rejected | [simulator/](../../simulator/README.md) |
| [hotswap_design.md](hotswap_design.md) | the hot-swap demo: programs, partners, how a run is compared with the program alone | [sw/tests/hotswap.py](../../sw/tests/hotswap.py), [demo](../08_demo_hotswap.md) |
| [scenario_design.md](scenario_design.md) | benches in YAML, start on the board | [host/scenario.py](../../host/scenario.py), [scenarios/](../../scenarios/README.md) |
| [pio_link_design.md](pio_link_design.md) | a faster host link with the RP2350's programmable IO | `PioPort` in `host/jspe.py`, [sw/pio_emu.py](../../sw/pio_emu.py) |
| [rnd_design.md](rnd_design.md) | random traffic for every program | `sw/tests/test_rnd.py`, `test/test_rnd.py` |
| [margin_design.md](margin_design.md) | how far a partner's clock may be off | `make margin`, four plots |
| [sigrok_check.md](sigrok_check.md) | outside decoders on our waveforms | `make sigrok` |
| [cycles_design.md](cycles_design.md) | cycle counts of every scenario | `scripts/cycles.py`, [data](../scenarios/README.md) |
| [power_matrix_design.md](power_matrix_design.md) | power of many workloads | `scripts/power_scn.py`, power workflow |
| [signoff_extras_design.md](signoff_extras_design.md) | power, delays and netlist equivalence | workflows power, sdf and neteq |
| [eth_rtl_design.md](eth_rtl_design.md) | first design of the Ethernet block | replaced by `eth_rx.md` for the receiver |
| [eth_rx_kit.md](eth_rx_kit.md) | test signals for the receiver | `sw/tests/eth_rx_stim.py` |
| [arp_tap_design.md](arp_tap_design.md) | Linux finds and pings the chip on a simulated network | `make interop-arp-rtl` |
| [fpga_one_board_design.md](fpga_one_board_design.md) | the FPGA prototype with two Cleos on one board | [fpga/](../../fpga/README.md) |
| [runner_design.md](runner_design.md) | one script for setup and every task | [cleo.sh](../../cleo.sh) |
| [entry_points.md](entry_points.md) | list of everything that can be started | the task of each, checked by `sw/tests/test_cleo_sh.py` |

## Reviews and studies

| File | What it is | Result |
|---|---|---|
| [flow_sweep.md](flow_sweep.md) | six layout trials for more speed or margin | none passed; the clock stays at 50 MHz |
| [sdc_review.md](sdc_review.md) | review of the timing constraints and the layout reports | found violations a green run had not shown |
| [backlog.md](backlog.md) | ideas for later, each checked against the chip | some built, some refused with a reason |
