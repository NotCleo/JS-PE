# Sign-off extras: power, SDF, netlist equivalence (design note, D453 to D455)

All three use the Gate 2 netlist (GDS run 49389605957, `src/` = tag rtl-freeze 2387fee) and run in CI only. No `src/` change. Netlist, SPEF, SDF and SDC are range-read from the run's artifacts (`scripts/gds_file.py`), never the whole zip.

## Power (D453, .github/workflows/power.yaml)
1. `test/power_gl.py` (cocotb, not counted as a system test) runs three scenarios at gate level with the ISS in lockstep: idle (reset, link synchronised, no program), UART TX + RX at 1 Mbaud with an SPI controller at 6.25 MHz on three engines, and 10BASE-T reception into the RX ring (clk 40 MHz, the rate the RX block needs).
2. `-DJSPE_POWER` makes tb.v dump the pins of every cell (level 2; OpenSTA matches VCD activity by pin name, net names give 43 of 102 866 pins) only while the test holds `vcd_on`: load and set-up traffic stays out of the window. `scripts/vcd_window.py` moves the window start to time 0.
3. OpenSTA of the sign-off LibreLane image (3.1.0rc1) reads netlist, SPEF, the run's SDC, the slow and typical liberty files and the VCD, then `report_power`.
4. Check of the set-up: without a VCD the same script must give the flow's 10.86 mW (typ) and 8.63 mW (slow). The job fails below 99 % annotated pins.

Limits: zero-delay simulation, so glitches are not counted; nominal SPEF only; no pad ring or board load beyond the SDC's 6 fF.

## SDF simulation (D454)
Slow-corner SDF of the flow on the same netlist at 50 MHz, 5 to 10 tests. First step: find out which SDF constructs the simulator applies (INTERCONNECT, COND IOPATH, SETUP / HOLD / RECOVERY / REMOVAL / WIDTH), with small directed cases whose result is known. The report lists what is checked and what is not.

## Netlist equivalence (D455)
Gold = RTL at rtl-freeze, gate = post-route netlist with the IHP cell models, SRAM macro black-boxed (its inputs become outputs to compare, A_DOUT a free shared input). Registers matched by name (re-encoded state machines by the synthesis log's code table), then combinational equivalence per register and output. Cones that do not close are listed and rest on the gate-level lockstep simulation.
