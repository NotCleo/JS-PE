# Gate-level simulation with the slow-corner SDF (D454)

as of `50c9b86` (final): netlist and `nom_slow_1p08V_125C` SDF of GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (Gate 2, `src/` = tag rtl-freeze; the final GDS run [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) has the same `src/` and sign-off numbers), 50 MHz. Source: [sdf run 50610217136](https://github.com/NotCleo/JS-PE/actions/runs/50610217136) on 50c9b86: 10 of 10 pass, 0 violations, least margins 8.492 ns setup and 0.810 ns hold, the same as the first green run [49666909540](https://github.com/NotCleo/JS-PE/actions/runs/49666909540) (2026-12-15, history).

**Result:** all 10 runs pass at the slow corner with 0 setup, hold or pulse-width violations and no X after reset. Least simulated margins: setup 8.492 ns, hold 0.810 ns. Output pins settle within 1.52 ns of the clock edge at the chip's `clk` pin.

| Test | Covers | Setup margin, ns |
|---|---|---|
| `test_reset_and_sync` | reset, link synchronisation | 9.653 |
| `test_load_readback` | SRAM write and read over the host link | 8.492 |
| `test_run_after_reset_word0_once` | program start after reset | 9.565 |
| `test_u3_u7_duplex` | UART, both directions | 8.492 |
| `test_sc1_ctrl_formats` | SPI controller | 8.492 |
| `test_st1_st2_tgt_modes` | SPI target | 8.492 |
| `test_ctrl_tgt_two_engines` | I2C controller and target on one bus | 8.492 |
| `test_c2_chip_rx` | CAN receive | 8.492 |
| `test_eth_rx_frames`, 25 ns | 10BASE-T receive at its rated 40 MHz clock | 12.135 |
| `test_eth_rx_frames`, 20 ns | the same at 50 MHz, line rate also 5/4 faster | 8.492 |

The least hold margin is 0.810 ns in every run (`u_pins.s1[3]` to `lvl_raw[3]`, flop to flop through one hold buffer). One power-up seed (1).

## What Icarus does with the SDF
Found with directed cases of known delay ([test/sdf_cases.v](../test/sdf_cases.v), first step of every job).

| SDF content | Icarus | In this set-up |
|---|---|---|
| INTERCONNECT (wire delay) | applied, with `-ginterconnect` | 46 881 wires; 22 487 of 0.000 ns left out for speed |
| IOPATH, rise and fall, max column (`-Tmax`) | applied | every logic cell and flop |
| COND IOPATH | applied, but an unconditional IOPATH after it overwrites it | the unconditional entries are moved first |
| IOPATH to one bit of a bus (SRAM `A_DOUT[n]`) | syntax error, rest of the file lost | one entry for the bus with the slowest bit |
| TIMINGCHECK (setup, hold, width) | **ignored** | separate checkers with the limits of the same SDF: 2 617 setup / hold pairs, 2 574 pulse widths ([test/sdf_check.v](../test/sdf_check.v)) |
| recovery, removal | ignored | none needed: reset is synchronous, every RESET_B pin is tied high |

## What it checks
- Function at the annotated delays: in the seven protocol runs every output pin is compared with the instruction-set model at every falling clock edge; the first three tests check the replies on the host link.
- Setup, hold and clock pulse width of every register and of the SRAM, on every edge these tests produce. The clock starts after 40 ns, when the logic has settled, so every check counts from the first edge.
- Power-up: registers and SRAM start from seeded random 0/1 (D441), and the job fails if any register captures X after 150 ns (reset is released at 180 ns or later).
- Inputs change 4 ns after the clock edge, the `set_input_delay` of the SDC.

## What it does not check
- A violation is reported and fails the job; it does not corrupt the register.
- Only paths that these tests toggle. STA covers all paths, so it stays the timing sign-off (setup +2.059 ns at this corner); simulated margins are larger, partly because STA adds 0.25 ns clock uncertainty and 5 % derating that the SDF does not hold (about 1 ns together), otherwise because the tests do not toggle the critical path.
- A pulse shorter than a gate or wire delay disappears (inertial delays), so glitches are not fully shown.
- Negative setup and hold limits count as 0 (stricter than the library).
- The SRAM is the PDK behavioural model with one delay for all output bits. No pads, no board, no metastability, one corner.

## Two test bench errors found on the way
The first run ([49625479973](https://github.com/NotCleo/JS-PE/actions/runs/49625479973)) had 7 lockstep failures without one timing violation. The bench changed `rst_n` on the clock edge itself. With real delays the clock reaches the first reset synchronizer flop about a nanosecond later, so the flop caught the new value on that same edge: it went high 1.430 ns after `rst_n`, against 21.430 ns with the input delay of the SDC. The chip then ran one clock ahead of the model. On hardware this is harmless (reset is asynchronous to the clock, and one clock more or less of reset changes nothing but the start); a lockstep comparison needs the exact clock. Fixed in the bench (test/tb.v, `in_delay`), no `src/` change.

The next run ([49644118544](https://github.com/NotCleo/JS-PE/actions/runs/49644118544)) passed 9 of 10; `test_ctrl_tgt_two_engines` read X on `uio_oe[1]` at cycle 70 101, the known X pessimism of X power-up ([VERIFICATION.md](VERIFICATION.md) section 8). The clock started at 0 ns, before the delayed logic had settled, so the first edge loaded X into registers and undid the random power-up: 7 453 991 X captures in `test_run_after_reset_word0_once`. With the clock held for 40 ns there are 5, all in the falling-edge sampler (`u_esmp.n1`, `u_esmp.n2`, `smp_neg`) and all before 82 ns, in reset. The results above are from after this fix.
