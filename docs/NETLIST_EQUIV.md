# Post-route netlist = RTL (D455)

as of `50c9b86` (final), on the Gate 2 netlist: `tt_um_notcleo_jspe.v` of GDS run [49389605957](https://github.com/NotCleo/JS-PE/actions/runs/49389605957), RTL `src/` = tag rtl-freeze (2387fee). Source: [neteq run 50610219945](https://github.com/NotCleo/JS-PE/actions/runs/50610219945) on `50c9b86` (final): 2 691 + 18 functions proven, 20 of 20 mutants caught, as in the first run, [49625708540](https://github.com/NotCleo/JS-PE/actions/runs/49625708540) (history). The final GDS run [50610213595](https://github.com/NotCleo/JS-PE/actions/runs/50610213595) has the same `src/` and sign-off numbers as the Gate 2 run.

**Result: the full proof closes; no part had to be left to simulation.** The netlist after synthesis, placement, clock tree, hold repair and routing computes the same function as the RTL in every output and every register, with the SRAM macro as a black box.

| Step | Result |
|---|---|
| Register pairing | RTL 2 566, netlist 2 573: 2 557 pairs by name; 16 netlist registers hold the 4 state machines that yosys re-encoded (`u_erx.fs`, `u_link.cur`, `u_link.p_st`, `u_link.rx_st`); 1 RTL register has no partner (below) |
| Clock pins | every register and the macro trace to `clk` through buffers and inverters only, with the same edge as in the RTL; falling edge only in `u_esmp.n1`, `u_esmp.n2` |
| Proof 1: 2 691 functions | equivalent: all outputs, all SRAM inputs, the next state of every register |
| Proof 2: 18 functions | equivalent: one clock of internal reset brings the re-encoded state machines into a matching state from any power-up state |
| Cell functions | 47 combinational cell types and the flop: liberty function (used here) = PDK Verilog model (used by gate-level simulation), every input pattern |
| Can it fail? | 20 netlist mutants (one random gate replaced): 20 fail the proof |

## Method
[scripts/neteq.py](../scripts/neteq.py), CI [neteq.yaml](../.github/workflows/neteq.yaml), about a minute. Yosys reduces both sides to AND / NOT gates and flops. Each side becomes one combinational network: inputs are the pins, the SRAM read data and the register state; outputs are the pins, the SRAM inputs and the next state. ABC `cec` compares the two networks. Registers pair one to one, so this is an inductive proof with no depth limit: equal state now gives equal outputs now and equal state after the clock.

- Re-encoded state machines: the pairing is the code table of the synthesis log (2-bit state to one-hot, partly also kept in binary). It is an assumption on the present state in proof 1, checked there on the next state, and established by reset in proof 2. The RTL states that have no code (3 in `u_erx.fs` and `u_link.rx_st`) are proven never entered.
- `u_link.tx_sh[8]` (stop bit of the link transmitter) has no reset and only ever loads 1. Synthesis replaced it by the constant 1; proof 1 shows that the value 1 is kept. The netlist therefore acts like an RTL that powered up with a 1 there.
- Registers without reset: for any power-up value in the netlist the statement holds for the RTL with the same power-up value.

## What it relies on
- The SRAM macro itself (PDK model, simulated in gate level only); its 91 input bits besides the clock are in the proof.
- Yosys reads the RTL both in synthesis and here: a misreading common to both would not show. The gate-level lockstep simulation (191/191 on 50c9b86, 167/167 at Gate 2) and the RTL simulation use Icarus instead.
- Layout = netlist is the flow's LVS (0 errors), not this proof. Timing is STA and the SDF simulation.
- Undriven nets and `x` in the RTL read as 0.
