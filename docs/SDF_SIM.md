# Gate-level simulation with the slow-corner SDF (D454)

as of the Gate 2 netlist: netlist and `nom_slow_1p08V_125C` SDF of GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957) (`src/` = tag rtl-freeze), 50 MHz. Source: [sdf run @RUN@](https://github.com/NotCleo/JS-PE/actions/runs/@RUN@).

**Result:** @RESULT@

@TABLE@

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
- Function at the annotated delays: every output pin compared with the instruction-set model at every falling clock edge.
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
